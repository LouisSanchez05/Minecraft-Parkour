"""Live development diagnostics; sampled and greedy attempts are distinct."""
import csv
import json
import random
from collections import Counter
from pathlib import Path
import numpy as np
import torch
from stable_baselines3 import PPO
from parkour.env import ParkourEnv
from parkour.__main__ import require_acceptance, fingerprint

require_acceptance()
root = Path('outputs/diagnostic_7168_v2')
root.mkdir(exist_ok=False, parents=True)
random.seed(0)
np.random.seed(0)
torch.manual_seed(0)
torch.set_num_threads(1)
model = PPO.load('outputs/ppo_resume_3072_retry_s0/model.zip', device='cpu')
env = ParkourEnv()
results = []
try:
    env.seed(0)
    with (root / 'trajectories.csv').open('x', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['mode','attempt','step','action','x','y','z','checkpoint',
                         'p_release','p_forward','p_forward_jump','p_back','p_left','p_right','reason'])
        for mode, count in [('deterministic', 1), ('sampled', 5)]:
            for attempt in range(count):
                obs = env.reset()
                actions = Counter()
                while True:
                    tensor = torch.as_tensor(obs[None, :])
                    with torch.no_grad():
                        latent_pi, _, latent_sde = model.policy._get_latent(tensor)
                        distribution = model.policy._get_action_dist_from_latent(
                            latent_pi, latent_sde=latent_sde).distribution
                        probs = distribution.probs[0].cpu().numpy()
                        action = int(probs.argmax() if mode == 'deterministic' else distribution.sample().item())
                    obs, reward, done, info = env.step(action)
                    actions[action] += 1
                    writer.writerow([mode,attempt,env.episode.steps,action,*env.episode.position,
                                     env.episode.checkpoint,*probs,info['termination_reason']])
                    if done:
                        results.append(dict(mode=mode,attempt=attempt,reason=info['termination_reason'],
                                            steps=info['simulator_steps'],checkpoint=info['furthest_checkpoint'],
                                            action_counts=dict(actions)))
                        f.flush()
                        print(results[-1], flush=True)
                        break
finally:
    env.close()
    (root / 'summary.json').write_text(json.dumps(dict(code_sha256=fingerprint(), seed=0,
                                                      attempts=results), indent=2))
