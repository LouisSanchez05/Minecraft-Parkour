"""Apply a single explicit entropy intervention when resuming legacy SB3 PPO."""
from types import SimpleNamespace
from unittest.mock import patch
from stable_baselines3 import PPO
from parkour.training import run

source = 'outputs/ppo_resume_16384_s0/model.zip'
args = SimpleNamespace(command='train', seed=0, steps=8192,
                       config='configs/ppo_low_entropy.json', resume=source,
                       output='outputs/ppo_entropy_0001_s0')
original_load = PPO.load

def load_with_intervention(*load_args, **load_kwargs):
    model = original_load(*load_args, **load_kwargs)
    if model.ent_coef != 0.01:
        raise ValueError('Unexpected source entropy coefficient')
    model.ent_coef = 0.001
    return model

with patch.object(PPO, 'load', side_effect=load_with_intervention):
    run(args)
