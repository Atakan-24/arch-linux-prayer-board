import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))

class ReadoutTest(unittest.TestCase):
    def test_seconds_independent_and_quiet(self):
        from board_readout import preferences, value
        p = preferences({'clock': {'seconds': True}, 'left': {'seconds': False}})
        self.assertEqual(value('12:34:56', p['clock']), '12:34:56')
        self.assertEqual(value('00:04:57', p['left']), '00:04')
        self.assertEqual(value('12:34:56', p['clock'], quiet=True), '12:34')
        self.assertEqual(value('—', p['left']), '—')

    def test_invalid_preferences_and_independent_defaults(self):
        from board_readout import preferences
        p = preferences({'clock': {'seconds': 'yes', 'scale': 0, 'gap': 99, 'hm': False, 'fill': 'oops'}, 'left': None})
        self.assertEqual(p['clock'], dict(seconds=False, scale=100, gap=0, hm=False, ms=True, fill='inherit', heading='both'))
        self.assertEqual(p['left'], dict(seconds=True, scale=100, gap=0, hm=True, ms=True, fill='inherit', heading='both'))

    def test_heading_scripts(self):
        from board_readout import heading
        self.assertEqual(heading('clock','latin','Time'),('al-waqt',''))
        self.assertEqual(heading('left','arabic','Left'),('','الْمُتَبَقِّي'))
        self.assertEqual(heading('clock','both','Uhrzeit'),('Uhrzeit','الْوَقْت'))

    def test_runs_keep_digit_groups_and_hide_only_punctuation(self):
        from board_readout import segments, preferences
        p = preferences({'left': {'hm': False, 'ms': True, 'scale': 50, 'gap': 8}})['left']
        for value in ('12:34:56','١٢:٣٤:٥٦'):
            runs = segments(value,p)
            self.assertEqual(runs, [(value[:2],100,True),(value[2],100,False),(value[3:5],100,True),(value[5],50,True),(value[6:],50,True)])
        self.assertEqual(segments('—',p), [('—',100,True)])
