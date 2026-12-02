"""One-gap acceptance and bounded curriculum experiment, separate from final task."""
import argparse
from dataclasses import asdict, replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import traceback
from parkour.__main__ import fingerprint, require_acceptance
from parkour.core import Course, Platform, scripted_action

ONE_GAP = replace(Course(), platforms=(Platform(0, 4), Platform(6, 10, 'gold_block')))
REPORT = Path('outputs/one_gap_acceptance.json')


def experiment_fingerprint():
    h = hashlib.sha256()
    h.update(fingerprint().encode())
    h.update(Path(__file__).read_bytes())
    return h.hexdigest()


def require_one_gap():
    require_acceptance()
    if not REPORT.exists():
        raise RuntimeError('Run one-gap smoke before curriculum training')
    report = json.loads(REPORT.read_text())
    checks = report.get('checks', {})
    if (not report.get('passed') or report.get('experiment_sha256') != experiment_fingerprint()
            or report.get('course') != json.loads(json.dumps(asdict(ONE_GAP)))
            or checks.get('resets', 0) < 20 or checks.get('scripted_successes') != 3
            or not all(checks.get(k) is True for k in ('same_spawn','forward','jump','fall_reset','timeout'))):
        raise RuntimeError('One-gap acceptance missing, failed, or stale')


def smoke():
    from parkour.env import ParkourEnv
    require_acceptance()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    report = dict(passed=False, experiment_sha256=experiment_fingerprint(),
                  original_code_sha256=fingerprint(), course=asdict(ONE_GAP), checks={},
                  created_utc=datetime.now(timezone.utc).isoformat())
    REPORT.write_text(json.dumps(report, indent=2))
    env = None
    try:
        env = ParkourEnv(course=ONE_GAP); env.seed(0); starts=[]
        for n in range(20):
            env.reset(); starts.append(env.episode.position); env.step(n % 6)
        report['checks']['resets'] = len(starts)
        report['checks']['same_spawn'] = all(max(abs(a-b) for a,b in zip(s,starts[0])) <= .02 for s in starts)
        if not report['checks']['same_spawn']: raise RuntimeError('Inconsistent spawn')
        env.reset(); z = env.episode.position[2]
        for _ in range(8):
            _, _, done, _ = env.step(1)
            if done: raise RuntimeError('Unexpected end during walking')
        if env.episode.position[2]-z < .1: raise RuntimeError('Forward motion absent')
        report['checks']['forward'] = True
        env.reset(); peak = env.episode.position[1]
        for _ in range(10):
            _, _, done, _ = env.step(2); peak=max(peak,env.episode.position[1])
            if done: break
        if peak < ONE_GAP.feet_y + .3: raise RuntimeError('Jump height absent')
        report['checks']['jump'] = True
        env.reset()
        for _ in range(ONE_GAP.max_steps):
            _, _, done, info = env.step(1)
            if done: break
        if not info['fell']: raise RuntimeError('Expected fall missing: '+str(info))
        env.reset(); report['checks']['fall_reset'] = True
        for attempt in range(3):
            env.reset()
            for _ in range(ONE_GAP.max_steps):
                _, _, done, info = env.step(scripted_action(env.episode))
                if done: break
            if not info['success']: raise RuntimeError('One-gap scripted failure: '+str(info))
        report['checks']['scripted_successes'] = 3
        env.reset()
        for _ in range(ONE_GAP.max_steps):
            _, _, done, info = env.step(0)
            if done: break
        if not info['timed_out'] or info['simulator_steps'] != ONE_GAP.max_steps:
            raise RuntimeError('One-gap timeout failure: '+str(info))
        report['checks']['timeout'] = True
        report['passed'] = True
    except Exception as error:
        report['error'] = repr(error)
        raise
    finally:
        REPORT.write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2), flush=True)
        if env: env.close()


def train(mode, seed=0, output=None):
    require_one_gap()
    from stable_baselines3 import PPO
    from stable_baselines3.common.monitor import Monitor
    from stable_baselines3.common.logger import configure
    from stable_baselines3.common.callbacks import CheckpointCallback
    from parkour.env import ParkourEnv
    from parkour.training import load_config
    import torch
    cfg=load_config('configs/ppo.json'); torch.set_num_threads(cfg['torch_threads'])
    out=Path(output or ('outputs/curriculum_'+mode+'_s'+str(seed))); out.mkdir(parents=True,exist_ok=False)
    plan = dict(mode=mode,seed=seed,config=cfg,original_code_sha256=fingerprint(),
                experiment_sha256=experiment_fingerprint(),one_gap=asdict(ONE_GAP),
                original_course=asdict(Course()),total_actions=8192,
                stages=[['one_gap',4096],['original',4096]] if mode=='curriculum' else [['original',8192]],
                selection='final model after all updates')
    (out/'plan.json').write_text(json.dumps(plan,indent=2))
    status=dict(status='running',stage=None,completed_actions=0)
    start=time.monotonic(); env=None; model=None
    try:
        for name,steps in plan['stages']:
            status['stage']=name
            (out/'status.json').write_text(json.dumps(status,indent=2))
            env=ParkourEnv(course=ONE_GAP if name=='one_gap' else Course()); env.seed(seed)
            monitored=Monitor(env,str(out/('episodes_'+name)),info_keywords=('success','fell','timed_out','termination_reason'))
            if model is None:
                kwargs={k:v for k,v in cfg.items() if k not in ('net_arch','torch_threads','checkpoint_every')}
                model=PPO('MlpPolicy',monitored,seed=seed,device='cpu',verbose=1,
                          policy_kwargs={'net_arch':[dict(pi=cfg['net_arch'],vf=cfg['net_arch'])],
                                         'activation_fn':torch.nn.Tanh,'optimizer_kwargs':{'eps':1e-5}},**kwargs)
                model.set_logger(configure(str(out), ['stdout','csv']))
            else:
                model.set_env(monitored); model._last_obs=None
            callback=CheckpointCallback(save_freq=1024,save_path=str(out),name_prefix='checkpoint')
            model.learn(total_timesteps=steps,callback=callback,reset_num_timesteps=(name==plan['stages'][0][0]))
            model.save(str(out/('model_after_'+name)))
            status['completed_actions']=int(model.num_timesteps)
            env.close(); env=None
        model.save(str(out/'model'))
        status['status']='complete'
    except BaseException as error:
        status.update(status='failed',error=repr(error))
        (out/'error.txt').write_text(traceback.format_exc())
        if model: model.save(str(out/'interrupted'))
        raise
    finally:
        if model: status['completed_actions']=int(model.num_timesteps)
        status['wall_seconds']=time.monotonic()-start
        (out/'status.json').write_text(json.dumps(status,indent=2))
        if env: env.close()


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=('smoke','curriculum','control'))
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--output')
    args=parser.parse_args()
    smoke() if args.command=='smoke' else train(args.command, args.seed, args.output)
