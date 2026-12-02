"""Trace sampled original-course attempts without modifying the environment."""
import csv
import hashlib
import json
import random
from pathlib import Path
import numpy as np
import torch
from stable_baselines3 import PPO
from parkour.__main__ import require_acceptance, fingerprint
from parkour.env import ParkourEnv

require_acceptance()
out = Path('outputs/curriculum_failure_trace')
out.mkdir(parents=True, exist_ok=False)
path = Path('outputs/ppo_entropy_0001_s0/model.zip')
model = PPO.load(str(path), device='cpu')
random.seed(44); np.random.seed(44); torch.manual_seed(44); torch.set_num_threads(1)
env = ParkourEnv()
rows = []
try:
    env.seed(44)
    with (out / 'trajectory.csv').open('x', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['attempt','step','action','x','y','z','checkpoint','reason'])
        for attempt in range(20):
            obs = env.reset()
            while True:
                action, _ = model.predict(obs, deterministic=False)
                obs, reward, done, info = env.step(int(action))
                x,y,z = env.episode.position
                writer.writerow([attempt,env.episode.steps,int(action),x,y,z,
                                 env.episode.checkpoint,info['termination_reason']])
                if done:
                    row = dict(attempt=attempt, reason=info['termination_reason'],
                               checkpoint=info['furthest_checkpoint'], steps=info['simulator_steps'],
                               x=x,y=y,z=z)
                    rows.append(row); handle.flush(); print(row, flush=True)
                    break
finally:
    env.close()
    (out / 'summary.json').write_text(json.dumps(dict(seed=44,requested=20,attempts=rows,
        code_sha256=fingerprint(),model_sha256=hashlib.sha256(path.read_bytes()).hexdigest()), indent=2))
