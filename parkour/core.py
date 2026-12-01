"""Course geometry and episode rules, independent of Minecraft and Gym."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Platform:
    z_min: int
    z_max: int  # Inclusive block coordinate; physical edge is z_max + 1.
    block: str = "stone"


@dataclass(frozen=True)
class Course:
    platforms: tuple = (
        Platform(0, 4), Platform(6, 10), Platform(12, 16, "gold_block")
    )
    block_y: int = 10
    x_min: int = -1
    x_max: int = 1
    spawn: tuple = (0.5, 11.0, 1.5)
    fall_y: float = 9.0
    max_steps: int = 600
    landing_tolerance: float = 0.06
    step_penalty: float = -0.01
    checkpoint_reward: float = 1.0
    success_reward: float = 10.0
    fall_penalty: float = -5.0

    @property
    def feet_y(self):
        return self.block_y + 1.0

    def platform_at(self, position):
        x, y, z = position
        # Require the player's center to be safely over the platform.
        if not self.x_min + 0.05 <= x <= self.x_max + 0.95:
            return None
        if abs(y - self.feet_y) > self.landing_tolerance:
            return None
        for index, platform in enumerate(self.platforms):
            if platform.z_min + 0.05 <= z <= platform.z_max + 0.95:
                return index
        return None

    def drawing_xml(self):
        # Clear the course volume, then draw the same platforms every reset.
        parts = ['<DrawCuboid x1="-5" y1="5" z1="-5" '
                 'x2="5" y2="20" z2="22" type="air"/>']
        for p in self.platforms:
            parts.append(
                '<DrawCuboid x1="{0}" y1="{1}" z1="{2}" '
                'x2="{3}" y2="{1}" z2="{4}" type="{5}"/>'.format(
                    self.x_min, self.block_y, p.z_min,
                    self.x_max, p.z_max, p.block
                )
            )
        return "\n".join(parts)


# Camera, attack, place, use and sprint are deliberately unavailable to policies.
ACTION_KEYS = ((), ("forward",), ("forward", "jump"),
               ("back",), ("left",), ("right",))


def action_from_id(action_id, noop):
    if isinstance(action_id, bool) or int(action_id) != action_id:
        raise ValueError("Action must be an integer ID")
    action_id = int(action_id)
    if not 0 <= action_id < len(ACTION_KEYS):
        raise ValueError("Action ID outside 0..5")
    action = noop()
    for key in ACTION_KEYS[action_id]:
        action[key] = 1
    return action


def read_position(observation):
    location = observation["location_stats"]
    position = tuple(float(location[key]) for key in ("xpos", "ypos", "zpos"))
    if not all(math.isfinite(value) for value in position):
        raise ValueError("Non-finite location received from Minecraft")
    return position


class Episode:
    def __init__(self, course=None):
        self.course = course or Course()
        self.reset(self.course.spawn)

    def reset(self, position):
        self.position = tuple(position)
        self.delta = (0.0, 0.0, 0.0)
        self.checkpoint = 0
        self.steps = 0
        self.total_reward = 0.0
        self.done = False
        self.reason = None

    def advance(self, position, backend_done=False):
        if self.done:
            raise RuntimeError("Episode ended; call reset before step")
        old = self.position
        self.position = tuple(position)
        self.delta = tuple(new - previous for new, previous in zip(position, old))
        self.steps += 1
        reward = self.course.step_penalty
        landed = self.course.platform_at(position)
        # Both samples must be at the physical block surface, not merely near
        # it or momentarily motionless at the apex of a jump.
        stable = (abs(position[1] - self.course.feet_y) <= 0.001
                  and abs(old[1] - self.course.feet_y) <= 0.001)
        if backend_done and self.steps < self.course.max_steps:
            self.reason = "backend_terminated"
        elif position[1] < self.course.fall_y:
            self.reason = "fall"
            reward += self.course.fall_penalty
        elif stable and landed == self.checkpoint + 1:
            self.checkpoint = landed
            reward += self.course.checkpoint_reward
            if landed == len(self.course.platforms) - 1:
                self.reason = "success"
                reward += self.course.success_reward
        if self.reason is None:
            if self.steps >= self.course.max_steps:
                self.reason = "timeout"
            elif backend_done:
                self.reason = "backend_terminated"
        self.done = self.reason is not None
        self.total_reward += reward
        return reward, self.done, {
            "success": self.reason == "success",
            "fell": self.reason == "fall",
            "timed_out": self.reason == "timeout",
            "termination_reason": self.reason,
            "furthest_checkpoint": self.checkpoint,
            "simulator_steps": self.steps,
            "episode_return": self.total_reward,
            "TimeLimit.truncated": self.reason == "timeout",
        }

    def features(self):
        x, y, z = self.position
        target = self.course.platforms[min(self.checkpoint + 1,
                                           len(self.course.platforms) - 1)]
        dx, dy, dz = self.delta
        # State-based task, not a visual policy. Velocities are per-step deltas.
        return [x / 4, (y - self.course.feet_y) / 4, z / 20,
                dx, dy, dz, (0.5 - x) / 4,
                (target.z_min + 0.5 - z) / 20,
                self.checkpoint / (len(self.course.platforms) - 1),
                self.steps / self.course.max_steps]


def scripted_action(episode):
    """Untrained position-based baseline; thresholds require live validation."""
    x, y, z = episode.position
    # With yaw=0 the player faces +z: left increases x, right decreases x.
    if x < 0.2:
        return 4
    if x > 0.8:
        return 5
    for platform in episode.course.platforms[:-1]:
        edge = platform.z_max + 1.0
        if edge - 0.8 <= z <= edge + 0.3:
            return 2
    return 1

