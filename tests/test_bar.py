import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))


class BarTest(unittest.TestCase):
    def test_no_invented_next_time(self):
        from prayer_bar import caption
        self.assertEqual(caption({'rows': []}), 'Prayer times unavailable')
        self.assertEqual(caption({'next_label': 'Fajr', 'next_time': '04:12'}), 'Fajr · 04:12')

    def test_two_rows_and_panel_output(self):
        from prayer_bar import bar_lines, panel
        snap = {'rows':[('Fajr','04:12')], 'next_label':'Fajr', 'next_time':'04:12', 'remaining':61}
        for layout, expected in [('below',['Fajr · 04:12','00:01:01']), ('above',['00:01:01','Fajr · 04:12']), ('hidden',['Fajr · 04:12'])]:
            self.assertEqual([text for _, text in bar_lines(snap, layout)], expected)
        import json
        self.assertEqual(json.loads(panel(snap,'waybar'))['text'], 'Fajr · 04:12')
        self.assertIn('Fajr   04:12', json.loads(panel(snap,'waybar'))['tooltip'])
        self.assertEqual(panel(snap,'polybar'), 'Fajr · 04:12')

    def test_optional_clock_and_validated_size(self):
        from prayer_bar import bar_lines, settings
        import json, tempfile
        snap = {'clock':'12:34:56','next_label':'Fajr','next_time':'04:12','remaining':61}
        self.assertEqual(bar_lines(snap,'hidden',show_clock=True), [('clock','12:34'),('time','Fajr · 04:12')])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'bar.json';path.write_text(json.dumps({'show_clock':True,'size':125,'clock':'#123456'}))
            p=settings(path);self.assertTrue(p['show_clock']);self.assertEqual(p['size'],125);self.assertEqual(p['clock'],'#123456')
            path.write_text(json.dumps({'show_clock':'true','size':300}));p=settings(path);self.assertFalse(p['show_clock']);self.assertEqual(p['size'],100)

    def test_xwayland_is_not_a_desktop_layer(self):
        from board_platform import native_x11
        self.assertFalse(native_x11('GdkX11Display', {'WAYLAND_DISPLAY': 'wayland-1'}))
        self.assertFalse(native_x11('GdkWaylandDisplay', {}))
        self.assertTrue(native_x11('GdkX11Display', {}))
