import contextlib
import csv
import io
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import importlib.util

from parkour.__main__ import FIELDS, summarize, evaluate


class SummaryTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('gym'), 'Legacy Gym runtime not installed')
    def test_reset_exception_is_retained_and_run_aborts(self):
        class BackendFailure:
            def seed(self, seed): pass
            def reset(self): raise OSError('reset connection lost')
            def close(self): pass
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'results.csv'
            args = SimpleNamespace(policy='random', seed=0, episodes=3, output=str(path))
            with patch('parkour.env.ParkourEnv', return_value=BackendFailure()), \
                    patch('parkour.__main__.require_acceptance'), \
                    patch('parkour.__main__.metadata'):
                with self.assertRaisesRegex(OSError, 'reset connection lost'):
                    evaluate(args)
            rows = list(csv.DictReader(path.open()))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['termination_reason'], 'backend_error')
            self.assertEqual(rows[0]['success'], 'False')
            self.assertIn('reset connection lost', rows[0]['error'])
            self.assertGreaterEqual(float(rows[0]['reset_wall_seconds']), 0)

    def test_failed_attempts_are_excluded_from_completion_time(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.csv"
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerow(dict(success=True, fell=False, timed_out=False,
                                     simulation_seconds=2, termination_reason="success"))
                writer.writerow(dict(success=False, fell=True, timed_out=False,
                                     simulation_seconds=100, termination_reason="fall"))
                writer.writerow(dict(success=False, fell=False, timed_out=True,
                                     simulation_seconds=30, termination_reason="timeout"))
            with contextlib.redirect_stdout(io.StringIO()):
                result = summarize(path)
            self.assertEqual(result["mean_success_simulation_seconds"], 2)
            self.assertAlmostEqual(result["completion_rate"], 1 / 3)
            self.assertAlmostEqual(result["falls_per_attempt"], 1 / 3)
            self.assertEqual(result["timeouts"], 1)

    def test_zero_successes_has_no_completion_time(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.csv"
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerow(dict(success=False, fell=True, timed_out=False,
                                     simulation_seconds=2, termination_reason="fall"))
            with contextlib.redirect_stdout(io.StringIO()):
                result = summarize(path)
            self.assertIsNone(result["mean_success_simulation_seconds"])

