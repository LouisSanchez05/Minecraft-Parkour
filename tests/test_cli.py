import contextlib
import csv
import io
from pathlib import Path
import tempfile
import unittest

from parkour.__main__ import FIELDS, summarize


class SummaryTests(unittest.TestCase):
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

