"""Trace a single greedy development attempt of the 23,552-action model."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import torch
from stable_baselines3 import PPO
from parkour.env import ParkourEnv
from parkour.__main__ import require_acceptance, fingerprint

require_acceptance()
path = Path('outputs/ppo_resume_16384_s0/model.zip')
out = Path('outputs/trace_greedy_23552')
out.mkdir(parents=True, exist_ok=False)
torch.set_num_threads(1)
model = PPO.load(str(path), device='cpu')
env = ParkourEnv()
counts = Counter()
try:
    env.seed(42)
    obs = env.reset()
    with (out / 'trajectory.csv').open('x', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['step','action','x','y','z','checkpoint','p_release','p_forward',
                         'p_forward_jump','p_back','p_left','p_right','reason'])
        while True:
            with torch.no_grad():
                latent, _, sde = model.policy._get_latent(torch.as_tensor(obs[None, :]))
                probs = model.policy._get_action_dist_from_latent(latent, latent_sde=sde).distribution.probs[0].numpy()
                action = int(probs.argmax())
            obs, _, done, info = env.step(action)
            counts[action] += 1
            writer.writerow([env.episode.steps, action, *env.episode.position, env.episode.checkpoint,
                             *probs, info['termination_reason']])
            if done:
                summary = dict(reason=info['termination_reason'], steps=info['simulator_steps'],
                               position=env.episode.position, action_counts=dict(counts),
                               model_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                               code_sha256=fingerprint(), seed=42)
                (out / 'summary.json').write_text(json.dumps(summary, indent=2))
                print(json.dumps(summary, indent=2), flush=True)
                break
finally:
    env.close()
