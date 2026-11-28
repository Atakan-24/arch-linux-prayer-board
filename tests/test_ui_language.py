import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import ui_language as ui


class InterfaceLanguage(unittest.TestCase):
    def test_preference_round_trip(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'language.json'
            self.assertEqual(ui.read_language(path), 'en')
            ui.save_language('de', path)
            self.assertEqual(ui.read_language(path), 'de')
            path.write_text('broken')
            self.assertEqual(ui.read_language(path), 'en')

    def test_calendar_and_overlay_names(self):
        from datetime import date
        self.assertEqual(ui.german_date(date(2026, 3, 2)), 'Mo, 2. Mär 2026')
        self.assertEqual(ui.tr('White Day 2/3', 'de'), 'Weißer Tag 2/3')
        self.assertEqual(ui.tr('in 25 days', 'de'), 'in 25 Tagen')
        self.assertEqual(ui.prayer_name('Sonnenaufgang', 'en'), 'Sunrise')
        self.assertEqual(ui.prayer_name('Sonnenaufgang', 'de'), 'Sonnenaufgang')
        self.assertEqual(ui.country_label('egypt', 'de'), 'Ägypten')
        self.assertEqual(ui.country_label('egypt', 'en'), 'Egypt')

    def test_board_picker_and_dialog(self):
        for source, expected in [('Time', 'Uhrzeit'), ('Country', 'Land'), ('Apply', 'Übernehmen'), ('الْفَجْر', 'الْفَجْر')]:
            self.assertEqual(ui.tr(source, 'de'), expected)
            self.assertEqual(ui.tr(source, 'en'), source)
