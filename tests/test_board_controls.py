import json, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import board_controls as b

class Controls(unittest.TestCase):
    def test_boundary(self):
        for mode, expected in [('zero',[1,0,9,0,0]),('ten',[1,10,9,10,0]),('alternate',[1,0,9,10,0])]:
            self.assertEqual([b.card_index(n,mode) for n in (21,20,19,10,0)],expected)
    def test_presets(self):
        fx={'other':4,**b.rain_preset({},'Current')}; b.save_rain(fx,'Night'); fx['regen'][1]=1
        saved=json.loads(json.dumps(fx)); self.assertEqual(b.rain_preset(saved,'Night'),b.rain_preset({},'Current')); self.assertNotEqual(b.rain_preset({},'Earlier'),b.rain_preset({},'Current')); self.assertEqual(saved['other'],4)
        with self.assertRaises(ValueError): b.save_rain(fx,'Current')
    def test_brightness(self):
        self.assertEqual(b.logo_color('#804020',50),'#402010'); self.assertEqual(b.logo_color('#804020',100),'#804020')
