"""Seeded development comparison using the standard evaluation recorder."""
import argparse
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import random
import numpy as np
import torch
from stable_baselines3 import PPO
from parkour.__main__ import evaluate, require_acceptance

parser = argparse.ArgumentParser()
parser.add_argument('--mode', choices=('greedy', 'sampled'), required=True)
parser.add_argument('--episodes', type=int, default=30)
parser.add_argument('--seed', type=int, default=42)
parser.add_argument('--output', required=True)
parser.add_argument('--model', default='outputs/ppo_resume_16384_s0/model.zip')
args = parser.parse_args()
if args.episodes < 1:
    parser.error('--episodes must be positive')
require_acceptance()
model_path = args.model
model = PPO.load(model_path, device='cpu')
torch.set_num_threads(1)
random.seed(args.seed)
np.random.seed(args.seed)
torch.manual_seed(args.seed)

class PolicyMode:
    def predict(self, observation, deterministic=True):
        return model.predict(observation, deterministic=args.mode == 'greedy')

evaluation = SimpleNamespace(command='evaluate', policy='ppo', model=model_path,
                             episodes=args.episodes, seed=args.seed, output=args.output,
                             action_selection=args.mode)
with patch('stable_baselines3.PPO.load', return_value=PolicyMode()):
    evaluate(evaluation)
