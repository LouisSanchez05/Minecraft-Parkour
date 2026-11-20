"""Adapter checks run when Gym is available; no Minecraft process required."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("gym"), "Legacy Gym runtime not installed")
class AdapterTests(unittest.TestCase):
    def setUp(self):
        from parkour.env import ParkourEnv

        class Actions:
            def noop(self):
                return {key: 0 for key in ("forward", "jump", "back", "left", "right")}

        class Backend:
            action_space = Actions()
            yaw = 0.0
            x = 0.5
            closed = False

            def observation(self, y=11.0, z=1.5):
                return {"location_stats": {"xpos": self.x, "ypos": y,
                        "zpos": z, "yaw": self.yaw, "pitch": 0.0}}

            def reset(self):
                return self.observation()

            def step(self, command):
                self.command = command
                return self.observation(y=8), 999, False, {}

            def close(self):
                self.closed = True

        self.backend = Backend()
        self.env = ParkourEnv(backend=self.backend)

    def tearDown(self):
        self.env.close()

    def test_no_step_before_reset(self):
        with self.assertRaises(RuntimeError):
            self.env.step(0)

    def test_fall_and_reset(self):
        features = self.env.reset()
        self.assertTrue(self.env.observation_space.contains(features))
        _, reward, done, info = self.env.step(2)
        self.assertTrue(done)
        self.assertTrue(info["fell"])
        self.assertAlmostEqual(reward, -5.01)  # Native reward 999 is ignored.
        self.assertEqual(self.backend.command["jump"], 1)
        with self.assertRaises(RuntimeError):
            self.env.step(0)
        self.env.reset()
        self.assertEqual(self.env.episode.steps, 0)

    def test_wrong_spawn_is_rejected(self):
        self.backend.x = 10
        with self.assertRaises(RuntimeError):
            self.env.reset()

    def test_wrong_camera_is_rejected(self):
        self.backend.yaw = 90
        with self.assertRaises(RuntimeError):
            self.env.reset()

