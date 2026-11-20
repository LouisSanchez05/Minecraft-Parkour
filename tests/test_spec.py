"""Mission XML checks in the MineRL runtime; no Minecraft launch required."""
import importlib.util
import unittest
import xml.etree.ElementTree as ET

from parkour.core import Course


@unittest.skipUnless(importlib.util.find_spec("minerl"), "MineRL runtime not installed")
class MissionTests(unittest.TestCase):
    def test_wrapper_owns_timeout(self):
        from parkour.spec import FixedParkourSpec

        spec = FixedParkourSpec()
        root = ET.fromstring(spec.to_xml())
        tags = [element.tag.rsplit("}", 1)[-1] for element in root.iter()]
        self.assertNotIn("ServerQuitFromTimeUp", tags)
        self.assertIn("ServerQuitWhenAnyAgentFinishes", tags)
        self.assertEqual(spec.max_episode_steps, Course().max_steps)
