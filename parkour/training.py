"""Reproducible, CPU PPO with explicit configuration and durable run status."""
import json
from pathlib import Path
import time
import traceback


def load_config(path):
    config = json.loads(Path(path).read_text(encoding='utf-8'))
    expected = {'n_steps', 'batch_size', 'n_epochs', 'learning_rate', 'gamma',
                'gae_lambda', 'clip_range', 'ent_coef', 'vf_coef',
                'max_grad_norm', 'net_arch', 'torch_threads', 'checkpoint_every'}
    if set(config) != expected:
        raise ValueError('PPO config must contain exactly: ' + ', '.join(sorted(expected)))
    for key in ('n_steps', 'batch_size', 'n_epochs', 'torch_threads', 'checkpoint_every'):
        if type(config[key]) is not int or config[key] <= 0:
            raise ValueError(key + ' must be a positive integer')
    if config['n_steps'] < 2 or config['batch_size'] < 2:
        raise ValueError('Rollout and batch sizes must be at least two')
    if config['n_steps'] % config['batch_size']:
        raise ValueError('batch_size must divide n_steps')
    for key in ('learning_rate', 'max_grad_norm'):
        if not 0 < config[key] < float('inf'):
            raise ValueError(key + ' must be finite and positive')
    for key in ('gamma', 'gae_lambda', 'clip_range'):
        if not 0 < config[key] <= 1:
            raise ValueError(key + ' must be in (0, 1]')
    for key in ('ent_coef', 'vf_coef'):
        if not 0 <= config[key] < float('inf'):
            raise ValueError(key + ' must be finite and nonnegative')
    if not config['net_arch'] or any(type(n) is not int or n <= 0 for n in config['net_arch']):
        raise ValueError('net_arch must list positive hidden-layer sizes')
    return config


def run(args):
    from parkour.__main__ import require_acceptance, metadata
    require_acceptance()
    config = load_config(args.config)
    if args.steps % config['n_steps']:
        raise ValueError('--steps must be a multiple of n_steps; no silent budget overshoot')
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.logger import configure
    from stable_baselines3.common.monitor import Monitor
    from parkour.env import ParkourEnv
    import torch

    destination = Path(args.output)
    destination.mkdir(parents=True, exist_ok=False)
    (destination / 'config.json').write_text(json.dumps(config, indent=2), encoding='utf-8')
    metadata(destination / 'metadata.json', args)
    torch.set_num_threads(config['torch_threads'])
    env = None
    model = None
    started = time.monotonic()
    status = {'status': 'running', 'requested_steps': args.steps, 'actual_steps': 0}
    status_path = destination / 'status.json'
    status_path.write_text(json.dumps(status, indent=2), encoding='utf-8')

    class EvidenceCallback(BaseCallback):
        def _on_step(self):
            if self.num_timesteps % config['checkpoint_every'] == 0:
                self.model.save(str(destination / ('checkpoint_%08d' % self.num_timesteps)))
            return True

    try:
        env = ParkourEnv()
        env.seed(args.seed)
        monitored = Monitor(env, str(destination / 'training'),
                            info_keywords=('success', 'fell', 'timed_out', 'termination_reason'))
        kwargs = {key: value for key, value in config.items()
                  if key not in ('net_arch', 'torch_threads', 'checkpoint_every')}
        if args.resume:
            import hashlib
            source = Path(args.resume)
            (destination / 'resume.json').write_text(json.dumps({
                'source': str(source), 'sha256': hashlib.sha256(source.read_bytes()).hexdigest()
            }, indent=2), encoding='utf-8')
            model = PPO.load(str(source), env=monitored, device='cpu')
            # The saved observation belongs to the old Minecraft process.
            # Force SB3 to reset the newly created environment before stepping.
            model._last_obs = None
            if model.n_steps != config['n_steps'] or model.batch_size != config['batch_size']:
                raise ValueError('Checkpoint rollout or batch size differs from config')
        else:
            model = PPO('MlpPolicy', monitored, seed=args.seed, device='cpu', verbose=1,
                        policy_kwargs={'net_arch': [dict(pi=config['net_arch'], vf=config['net_arch'])],
                                       'activation_fn': torch.nn.Tanh,
                                       'optimizer_kwargs': {'eps': 1e-5}}, **kwargs)
        model.set_logger(configure(str(destination), ['stdout', 'csv']))
        (destination / 'architecture.txt').write_text(str(model.policy), encoding='utf-8')
        model.learn(total_timesteps=args.steps, callback=EvidenceCallback(),
                    reset_num_timesteps=not bool(args.resume))
        model.save(str(destination / 'model'))
        status['status'] = 'complete'
    except BaseException as error:
        status.update(status='failed', error=repr(error))
        (destination / 'error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        if model is not None:
            model.save(str(destination / 'interrupted'))
        raise
    finally:
        status.update(actual_steps=int(model.num_timesteps) if model else 0,
                      wall_seconds=time.monotonic() - started)
        status_path.write_text(json.dumps(status, indent=2), encoding='utf-8')
        if env is not None:
            env.close()
