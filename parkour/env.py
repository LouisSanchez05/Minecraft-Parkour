"""Old-Gym adapter for MineRL 0.4.4 and Stable-Baselines3 1.2.0."""

import gym
import numpy as np

from parkour.core import Course, Episode, ACTION_KEYS, action_from_id, read_position


class ParkourEnv(gym.Env):
    metadata = {"render.modes": ["human"]}

    def __init__(self, backend=None, course=None):
        self.course = course or Course()
        if backend is None:
            from parkour.spec import FixedParkourSpec
            backend = FixedParkourSpec(self.course).make()
        self.backend = backend
        self.episode = Episode(self.course)
        self.action_space = gym.spaces.Discrete(len(ACTION_KEYS))
        self.observation_space = gym.spaces.Box(
            low=-np.inf, high=np.inf, shape=(10,), dtype=np.float32)
        self.last_raw = None
        self.ready = False

    def seed(self, seed=None):
        self.action_space.seed(seed)
        self.backend.seed(seed)
        return [seed]

    def reset(self):
        self.ready = False
        self.last_raw = self.backend.reset()
        position = read_position(self.last_raw)
        # Fail immediately if the mission spawned incorrectly or returned defaults.
        if any(abs(actual - expected) > 0.15
               for actual, expected in zip(position, self.course.spawn)):
            raise RuntimeError("Unexpected reset position: {} (expected {})".format(
                position, self.course.spawn))
        location = self.last_raw["location_stats"]
        yaw = float(location["yaw"])
        pitch = float(location["pitch"])
        if abs((yaw + 180) % 360 - 180) > 0.1 or abs(pitch) > 0.1:
            raise RuntimeError("Unexpected reset camera: yaw={}, pitch={}".format(yaw, pitch))
        self.episode.reset(position)
        self.ready = True
        return np.asarray(self.episode.features(), dtype=np.float32)

    def step(self, action):
        if not self.ready or self.episode.done:
            raise RuntimeError("Call reset before stepping a new episode")
        command = action_from_id(action, self.backend.action_space.noop)
        self.last_raw, _, backend_done, backend_info = self.backend.step(command)
        reward, done, info = self.episode.advance(
            read_position(self.last_raw), backend_done)
        info["backend_info"] = backend_info
        return np.asarray(self.episode.features(), dtype=np.float32), reward, done, info

    def render(self, mode="human"):
        return self.backend.render()

    def close(self):
        self.ready = False
        self.backend.close()

