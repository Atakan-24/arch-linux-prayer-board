import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import board_controls as controls


class Idle(unittest.TestCase):
    def test_quiet_and_dim_have_independent_thresholds(self):
        self.assertTrue(hasattr(controls, 'idle_state'))
        state = controls.idle_state
        self.assertEqual(state({}, 86400), (False, False))
        self.assertEqual(state({'quiet': 1, 'dim': 5}, 60), (True, False))
        self.assertEqual(state({'quiet': 1, 'dim': 5}, 300), (True, True))
        self.assertEqual(state({'dim': 1}, 60), (False, True))
        self.assertEqual(state({'quiet': 1, 'dim': 5}, 0), (False, False))
