from dataclasses import replace
import unittest
import xml.etree.ElementTree as ET

from parkour.core import Course, Episode, action_from_id, read_position, scripted_action


class EpisodeTests(unittest.TestCase):
    def setUp(self):
        self.episode = Episode()

    def land(self, z):
        self.episode.advance((0.5, 11.5, z))
        self.episode.advance((0.5, 11.0, z))
        return self.episode.advance((0.5, 11.0, z))

    def test_airborne_crossing_does_not_reward(self):
        reward, done, _ = self.episode.advance((0.5, 11.4, 7))
        self.assertAlmostEqual(reward, -0.01)
        self.assertFalse(done)
        self.assertEqual(self.episode.checkpoint, 0)

    def test_landing_requires_vertical_settling(self):
        self.episode.advance((0.5, 12, 7))
        reward, _, _ = self.episode.advance((0.5, 11, 7))
        self.assertAlmostEqual(reward, -0.01)
        self.assertEqual(self.episode.checkpoint, 0)
        self.assertAlmostEqual(self.episode.advance((0.5, 11, 7))[0], 0.99)

    def test_checkpoint_cannot_be_farmed(self):
        self.land(7)
        for _ in range(5):
            self.episode.advance((0.5, 11, 2))
            reward, done, _ = self.episode.advance((0.5, 11, 7))
            self.assertAlmostEqual(reward, -0.01)
            self.assertFalse(done)
        self.assertEqual(self.episode.checkpoint, 1)

    def test_finish_requires_previous_platform(self):
        reward, done, _ = self.land(14)
        self.assertFalse(done)
        self.assertEqual(self.episode.checkpoint, 0)
        self.assertAlmostEqual(reward, -0.01)

    def test_hovering_near_finish_is_not_a_landing(self):
        self.land(7)
        for y in (11.04, 11.04, 11.02, 11.01, 11.005):
            _, done, info = self.episode.advance((0.5, y, 14))
            self.assertFalse(done)
            self.assertFalse(info['success'])
        self.assertFalse(self.episode.advance((0.5, 11, 14))[1])
        self.assertTrue(self.episode.advance((0.5, 11, 14))[2]['success'])

    def test_backend_exit_over_finish_does_not_claim_success(self):
        self.land(7)
        _, _, info = self.episode.advance((0.5, 11, 14), backend_done=True)
        self.assertFalse(info['success'])
        self.assertEqual(info['termination_reason'], 'backend_terminated')

    def test_finish_is_terminal_and_awarded_once(self):
        self.land(7)
        reward, done, info = self.land(14)
        self.assertTrue(done)
        self.assertTrue(info["success"])
        self.assertFalse(info["fell"])
        self.assertAlmostEqual(reward, 10.99)
        with self.assertRaises(RuntimeError):
            self.episode.advance((0.5, 11, 14))

    def test_fall_penalty_and_reset(self):
        self.land(7)
        reward, done, info = self.episode.advance((0.5, 8.9, 11.5))
        self.assertTrue(done)
        self.assertTrue(info["fell"])
        self.assertAlmostEqual(reward, -5.01)
        self.episode.reset(self.episode.course.spawn)
        self.assertEqual(self.episode.steps, 0)
        self.assertEqual(self.episode.checkpoint, 0)
        self.assertEqual(self.episode.total_reward, 0)
        self.assertFalse(self.episode.done)
        self.assertEqual(self.episode.delta, (0, 0, 0))
        self.assertAlmostEqual(self.land(7)[0], 0.99)

    def test_timeout_is_distinct_from_fall(self):
        episode = Episode(replace(Course(), max_steps=2))
        self.assertFalse(episode.advance(episode.course.spawn)[1])
        _, done, info = episode.advance(episode.course.spawn)
        self.assertTrue(done)
        self.assertTrue(info["timed_out"])
        self.assertTrue(info["TimeLimit.truncated"])
        self.assertFalse(info["fell"])

    def test_backend_termination_is_not_success(self):
        _, done, info = self.episode.advance((0.5, 11, 2), backend_done=True)
        self.assertTrue(done)
        self.assertFalse(info["success"])
        self.assertEqual(info["termination_reason"], "backend_terminated")

    def test_idle_reaches_full_budget(self):
        for step in range(1, self.episode.course.max_steps + 1):
            _, done, info = self.episode.advance(self.episode.course.spawn)
            self.assertEqual(done, step == self.episode.course.max_steps)
        self.assertTrue(info["timed_out"])
        self.assertTrue(info["TimeLimit.truncated"])
        self.assertEqual(info["simulator_steps"], 600)

    def test_early_backend_exit_is_not_relabelled_as_timeout(self):
        for _ in range(577):
            self.episode.advance(self.episode.course.spawn)
        _, done, info = self.episode.advance(
            self.episode.course.spawn, backend_done=True)
        self.assertTrue(done)
        self.assertEqual(info["simulator_steps"], 578)
        self.assertEqual(info["termination_reason"], "backend_terminated")
        self.assertFalse(info["timed_out"])

    def test_outside_platform_cannot_reward(self):
        for position in ((4, 11, 7), (0.5, 11, 5.5), (0.5, 11, 11.5)):
            self.assertIsNone(Course().platform_at(position))

    def test_actions_release_previous_keys(self):
        noop = lambda: {key: 0 for key in ("forward", "jump", "attack", "sprint")}
        jumping = action_from_id(2, noop)
        walking = action_from_id(1, noop)
        self.assertEqual(jumping["jump"], 1)
        self.assertEqual(walking["jump"], 0)
        self.assertEqual(walking["forward"], 1)
        for action_id in range(6):
            command = action_from_id(action_id, noop)
            self.assertEqual(command["attack"], 0)
            self.assertEqual(command["sprint"], 0)
        for invalid in (-1, 6, 1.5, True):
            with self.assertRaises(ValueError):
                action_from_id(invalid, noop)

    def test_observation_keys_match_minerl_location_handler(self):
        raw = {"location_stats": {"xpos": 0.5, "ypos": 11, "zpos": 1.5}}
        self.assertEqual(read_position(raw), Course().spawn)
        raw["location_stats"]["xpos"] = float("nan")
        with self.assertRaises(ValueError):
            read_position(raw)

    def test_course_has_two_one_block_gaps(self):
        course = Course()
        for left, right in zip(course.platforms, course.platforms[1:]):
            self.assertEqual(right.z_min - left.z_max - 1, 1)
        xml = ET.fromstring("<Drawing>" + course.drawing_xml() + "</Drawing>")
        self.assertEqual(len(xml), 4)
        self.assertEqual(xml[-1].attrib["type"], "gold_block")

    def test_features_reset_progress_and_time(self):
        self.land(7)
        self.assertGreater(self.episode.features()[-1], 0)
        self.episode.reset(Course().spawn)
        self.assertEqual(len(self.episode.features()), 10)
        self.assertEqual(self.episode.features()[-2:], [0, 0])

    def test_scripted_centering_matches_south_facing_camera(self):
        self.episode.reset((-0.5, 11, 2))
        self.assertEqual(scripted_action(self.episode), 4)  # Left = +x at yaw 0.
        self.episode.reset((1.5, 11, 2))
        self.assertEqual(scripted_action(self.episode), 5)  # Right = -x at yaw 0.


if __name__ == "__main__":
    unittest.main()

