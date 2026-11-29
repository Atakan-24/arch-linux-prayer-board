"""Portable appearance defaults and narrow reset contract."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))


class Appearance(unittest.TestCase):
    def test_fresh_profile_stays_current_after_board_mirror_exists(self):
        from board_appearance import profile, defaults
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'location.json').write_text('[]')
            self.assertEqual(profile(p), 'current')
            (p / 'spiegel.json').write_text('[]')
            self.assertEqual(profile(p), 'current')
            d = defaults(profile(p))
            self.assertEqual(d['farben.json']['Next prayer time'], '#e8c194')
            self.assertEqual(d['kunst.json']['second_card'], 0)
            self.assertEqual(d['kunst.json']['bereiche']['Local time'][-1], '#ffffff')
            self.assertEqual(d['arch-art.json'], [3,1050,533,1010,100,1,4050,'#d8b786'])
            self.assertEqual(d['readouts.json']['clock']['fill'], 'micro')
            self.assertEqual(d['readouts.json']['left']['fill'], 'plain')

    def test_existing_implicit_defaults_remain_legacy(self):
        from board_appearance import profile, defaults
        for filename in ('spiegel.json', 'kunst.json', 'named-styles.json', 'readouts.json'):
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp)
                (p / filename).write_text('{}')
                self.assertEqual(profile(p), 'legacy')
                d = defaults(profile(p))
                self.assertEqual(d['kunst.json'].get('second_card', 1), 1)
                self.assertEqual(d['farben.json']['Number cards'], '#deb58c')
                self.assertEqual((p / filename).read_text(), '{}')

    def test_reset_only_replaces_appearance_and_preserves_nested_presets(self):
        from board_appearance import defaults, reset
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            preserved = {n: b'{"untouched":true}\n' for n in ('named-styles.json','stil-wueste.json','location.json','display-power.json','logo-launch.json','language.json','times-local.json','bar.json','cache.json')}
            for n, raw in preserved.items(): (p/n).write_bytes(raw)
            old = {'rain_presets': {'My rain': {'regen': [1]}}, 'cpu_saver': True, 'future_setting': 42, 'second_card': 3, 'elements': {'private': [1]}}
            (p/'kunst.json').write_text(json.dumps(old))
            reset(p)
            expected = defaults('current')
            expected['kunst.json'].update({k: old[k] for k in ('rain_presets','cpu_saver','future_setting')})
            for n, val in expected.items(): self.assertEqual(json.loads((p/n).read_text()), val)
            for n, raw in preserved.items(): self.assertEqual((p/n).read_bytes(), raw)

    def test_no_card_is_texured_as_selected_when_tracking_is_off(self):
        from view import seconds_card_fill
        for n in range(1,12): self.assertEqual(seconds_card_fill(f'quiz-big:{n}', -1, 2, 0), 3)
        self.assertEqual(seconds_card_fill('quiz-big-open:8', -1, 2, 0), 0)
