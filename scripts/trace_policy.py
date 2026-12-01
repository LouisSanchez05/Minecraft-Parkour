"""One diagnostic trajectory, independent of the final evaluation set."""
import csv
from pathlib import Path
from stable_baselines3 import PPO
from parkour.env import ParkourEnv
from parkour.__main__ import require_acceptance

require_acceptance()
path = Path('docs/evidence/current/pilot_trajectory.csv')
model = PPO.load('outputs/ppo_pilot_s0/model.zip', device='cpu')
env = ParkourEnv()
try:
    env.seed(0)
    obs = env.reset()
    with path.open('x', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['step', 'action', 'x', 'y', 'z', 'dy', 'reward', 'checkpoint', 'reason'])
        while True:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, done, info = env.step(int(action))
            writer.writerow([env.episode.steps, int(action), *env.episode.position,
                             env.episode.delta[1], reward, env.episode.checkpoint,
                             info['termination_reason']])
            if done: break
finally:
    env.close()
