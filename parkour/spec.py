"""MineRL 0.4.4 mission definition. Import only in the legacy runtime."""

from minerl.herobraine.env_specs.simple_embodiment import SimpleEmbodimentEnvSpec
from minerl.herobraine.hero import handlers

from parkour.core import Course


class FixedParkourSpec(SimpleEmbodimentEnvSpec):
    def __init__(self, course=None):
        self.course = course or Course()
        super().__init__("FixedParkour-v0", max_episode_steps=self.course.max_steps,
                         resolution=(64, 64))

    def create_observables(self):
        return super().create_observables() + [
            handlers.ObservationFromCurrentLocation(),
            handlers.ObservationFromLifeStats(),
        ]

    def create_agent_start(self):
        return [handlers.AgentStartPlacement(*self.course.spawn, yaw=0, pitch=0),
                handlers.SimpleInventoryAgentStart([])]

    def create_rewardables(self):
        # All rewards and terminal conditions are calculated by our wrapper.
        return []

    def create_agent_handlers(self):
        return []

    def create_server_world_generators(self):
        return [handlers.FlatWorldGenerator(force_reset=True,
                                            generatorString="1;7,2x3,2;1"),
                handlers.DrawingDecorator(self.course.drawing_xml())]

    def create_server_initial_conditions(self):
        return [handlers.TimeInitialCondition(False, 6000),
                handlers.WeatherInitialCondition("clear"),
                handlers.SpawningInitialCondition("false")]

    def create_server_decorators(self):
        return []

    def create_server_quit_producers(self):
        # Episode.advance owns the action-step budget. A server time limit also
        # counts mission ticks outside our step loop (including startup), so a
        # nominally equal limit can kill Minecraft before the wrapper times out.
        return [handlers.ServerQuitWhenAnyAgentFinishes()]

    def is_from_folder(self, folder):
        return False  # No demonstration dataset is used.

    def determine_success_from_rewards(self, rewards):
        # Native rewards are empty; wrapper info['success'] is authoritative.
        return False

    def get_docstring(self):
        return "Three fixed platforms with two one-block gaps; state-based control."

