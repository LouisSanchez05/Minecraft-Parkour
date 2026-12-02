import json
import unittest
from dataclasses import asdict
from unittest.mock import patch

from parkour.core import Episode
from scripts.curriculum import ONE_GAP, require_one_gap


class CurriculumTests(unittest.TestCase):
    def test_one_gap_requires_surface_landing(self):
        episode = Episode(ONE_GAP)
        for y in (11.04, 11.04, 11.005):
            _, done, info = episode.advance((0.5, y, 7))
            self.assertFalse(done)
            self.assertFalse(info['success'])
        self.assertFalse(episode.advance((0.5, 11, 7))[1])
        _, done, info = episode.advance((0.5, 11, 7))
        self.assertTrue(done)
        self.assertTrue(info['success'])

    def test_gate_rejects_stale_and_incomplete_reports(self):
        report = dict(passed=True, experiment_sha256='current',
                      course=json.loads(json.dumps(asdict(ONE_GAP))),
                      checks=dict(resets=20, scripted_successes=3, same_spawn=True,
                                  forward=True, jump=True, fall_reset=True, timeout=True))
        with patch('scripts.curriculum.require_acceptance'), \
                patch('scripts.curriculum.experiment_fingerprint', return_value='current'), \
                patch('pathlib.Path.exists', return_value=True), \
                patch('pathlib.Path.read_text', return_value=json.dumps(report)):
            require_one_gap()
        for bad in (dict(report, experiment_sha256='stale'), dict(report, checks={}),
                    dict(report, course={})):
            with patch('scripts.curriculum.require_acceptance'), \
                    patch('scripts.curriculum.experiment_fingerprint', return_value='current'), \
                    patch('pathlib.Path.exists', return_value=True), \
                    patch('pathlib.Path.read_text', return_value=json.dumps(bad)):
                with self.assertRaises(RuntimeError): require_one_gap()
