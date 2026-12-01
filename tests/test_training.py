import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from parkour.__main__ import require_acceptance
from parkour.training import load_config


class TrainingTests(unittest.TestCase):
    def test_gate_rejects_stale_failed_or_incomplete_reports(self):
        good = dict(passed=True, code_sha256='current', checks=dict(
            resets=20, scripted_successes=3, same_spawn=True, forward=True,
            jump=True, fall_and_reset=True, timeout=True))
        for report in (dict(good, passed=False), dict(good, code_sha256='stale'),
                       dict(good, checks={}), dict(good, checks=dict(good['checks'], resets=1))):
            with patch('parkour.__main__.fingerprint', return_value='current'), \
                    patch('pathlib.Path.exists', return_value=True), \
                    patch('pathlib.Path.read_text', return_value=json.dumps(report)):
                with self.assertRaises(RuntimeError):
                    require_acceptance()
        with patch('parkour.__main__.fingerprint', return_value='current'), \
                patch('pathlib.Path.exists', return_value=True), \
                patch('pathlib.Path.read_text', return_value=json.dumps(good)):
            require_acceptance()

    def test_bad_config_fails_before_launch(self):
        config = load_config('configs/ppo.json')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'config.json'
            for update in ({'batch_size': 63}, {'gamma': 1.5}, {'net_arch': []}, {'ent_coef': -1}):
                path.write_text(json.dumps(dict(config, **update)))
                with self.assertRaises(ValueError):
                    load_config(path)
