"""Exercise the actual board, settings selector and modal dialog under Xvfb."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
try:
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk
except (ImportError, ValueError):
    Gtk = None


def widgets(widget):
    yield widget
    if isinstance(widget, Gtk.MenuButton) and widget.get_popover():
        yield from widgets(widget.get_popover())
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from widgets(child)


def separate_application(test):
    """Each Gtk.Application owns process-global D-Bus exports."""
    from functools import wraps
    import subprocess
    @wraps(test)
    def run(self):
        if os.getenv('BOARD_GTK_TEST') == self.id():
            return test(self)
        env = dict(os.environ, BOARD_GTK_TEST=self.id())
        subprocess.run([sys.executable, '-m', 'unittest', self.id()], cwd=Path(__file__).parent, env=env, check=True)
    return run


@unittest.skipUnless(Gtk and os.getenv('DISPLAY'), 'requires GTK 3 and an isolated X display')
class BoardLanguage(unittest.TestCase):
    @separate_application
    def test_quiet_render_and_wake(self):
        import time
        import view
        from gi.repository import GLib
        snap=dict(date='2026-11-28',clock='04:00:00',available=True,rows=[('Fajr','04:12')],next_label='Fajr',next_time='04:12',remaining=720,phase='normal')
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp), patch('time.monotonic',return_value=10.) as now:
            app=view.make_application(lambda:snap);app.register(None);app.activate();win=app.get_active_window()
            def tick():
                loop=GLib.MainLoop();GLib.timeout_add(1700,lambda:(loop.quit(),False)[1]);loop.run()
            try:
                nodes=list(widgets(win));cards=next(w for w in nodes if isinstance(w,Gtk.Expander) and w.get_label_widget() and w.get_accessible().get_name()=='الْأَرْقَام')
                count=next(w for w in nodes if getattr(w,'countdown',False) and not w.eastern)
                self.assertEqual(count.get_text(),'00:12:00');self.assertTrue(cards.get_visible())
                next(w for w in nodes if isinstance(w,Gtk.Button) and w.get_label()=='Display & power').clicked()
                dlg=next(w for w in Gtk.Window.list_toplevels() if w.get_title()=='Display & power');next(w for w in widgets(dlg) if isinstance(w,Gtk.ComboBoxText)).set_active_id('1');dlg.response(Gtk.ResponseType.OK)
                tick();now.return_value+=61;tick();self.assertFalse(cards.get_visible());self.assertEqual(count.get_text(),'00:12')
                from gi.repository import Gdk
                win.emit('motion-notify-event',Gdk.Event.new(Gdk.EventType.MOTION_NOTIFY));tick()
                self.assertTrue(cards.get_visible());self.assertEqual(count.get_text(),'00:12:00')
            finally:win.destroy()

    @separate_application
    def test_readout_format_dialog(self):
        import view
        from gi.repository import GLib
        snap=dict(date='2026-11-28',clock='04:00:33',available=True,rows=[('Fajr','04:12')],next_label='Fajr',next_time='04:12',remaining=721,phase='normal')
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp):
            app=view.make_application(lambda:snap);app.register(None);app.activate();win=app.get_active_window()
            try:
                nodes=list(widgets(win))
                clock=next(w for w in nodes if hasattr(w,'countdown') and not w.countdown and not w.eastern)
                count=next(w for w in nodes if getattr(w,'countdown',False) and not w.eastern)
                self.assertEqual(clock.get_text(),'04:00')
                self.assertEqual(count.get_text(),'00:12:01')
                btn=next(w for w in nodes if isinstance(w,Gtk.Button) and w.get_label()=='Readout format')
                for response in (Gtk.ResponseType.CANCEL,Gtk.ResponseType.OK):
                    btn.clicked()
                    dlg=next(w for w in Gtk.Window.list_toplevels() if w.get_title()=='Readout format')
                    controls={w.get_accessible().get_name():w for w in widgets(dlg) if isinstance(w,(Gtk.CheckButton,Gtk.SpinButton))}
                    controls['Clock: Show seconds'].set_active(True)
                    controls['Countdown: Show seconds'].set_active(False)
                    controls['Clock: HH:MM separator'].set_active(False)
                    controls['Clock: Seconds size (%)'].set_value(50)
                    controls['Clock: Separator spacing (%)'].set_value(9)
                    next(w for w in widgets(dlg) if isinstance(w,Gtk.ComboBoxText) and w.get_accessible().get_name()=='Clock: Heading script').set_active_id('latin')
                    dlg.response(response)
                    if response==Gtk.ResponseType.CANCEL:
                        self.assertEqual(clock.get_text(),'04:00');self.assertFalse((Path(tmp)/'.config/arch-prayer-board/readouts.json').exists())
                self.assertEqual(clock.get_text(),'04:00:33')
                self.assertEqual(count.get_text(),'00:12')
                self.assertIn('al-waqt',[w.get_text() for w in nodes if isinstance(w,Gtk.Label) and w.get_mapped()])
                self.assertNotIn('الْوَقْت',[w.get_text() for w in nodes if isinstance(w,Gtk.Label) and w.get_mapped()])
                from board_readout import read
                prefs=read(Path(tmp)/'.config/arch-prayer-board/readouts.json')
                self.assertEqual((prefs['clock']['hm'],prefs['clock']['scale'],prefs['clock']['gap']),(False,50,9))
                loop=GLib.MainLoop();GLib.timeout_add(250,lambda:(loop.quit(),False)[1]);loop.run()
                self.assertEqual([lay.get_text() for lay,_,_ in clock.runs],['04','00',':','33'])
                clock_ar=next(w for w in nodes if hasattr(w,'countdown') and not w.countdown and w.eastern)
                clock.get_parent().set_visible_child(clock_ar)
                loop=GLib.MainLoop();GLib.timeout_add(250,lambda:(loop.quit(),False)[1]);loop.run()
                self.assertEqual([lay.get_text() for lay,_,_ in clock_ar.runs],['٠٤','٠٠',':','٣٣'])
            finally:win.destroy()

    def test_language_reload_preserves_overlay_mode(self):
        import subprocess
        probe = '''import sys
from gi.repository import GLib
import ui_language as ui
if ui.LANGUAGE == 'de':
    print(ui.tr('Open board'), sys.argv[1])
else:
    ui.watch_preference(GLib)
    ui.save_language('de')
    GLib.MainLoop().run()
'''
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'watch.py'
            script.write_text(probe)
            env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, PYTHONPATH=str(Path(__file__).resolve().parents[1] / 'app'))
            result = subprocess.run([sys.executable, str(script), '--bar'], env=env, capture_output=True, text=True, timeout=8, check=True)
            self.assertEqual(result.stdout.strip(), 'Gebetstafel öffnen --bar')

    @separate_application
    def test_picker_and_overlay(self):
        from importlib.util import spec_from_file_location, module_from_spec
        from unittest.mock import patch
        import prayer_bar
        import ui_language as ui
        with patch.object(ui, 'LANGUAGE', 'de'):
            spec = spec_from_file_location('city_picker', Path(ui.__file__).with_name('city-picker.py'))
            picker = module_from_spec(spec)
            spec.loader.exec_module(picker)
            app = Gtk.Application(application_id='test.board.Picker')
            app.register(None)
            picker.show(app)
            win = app.get_active_window()
            children = list(widgets(win))
            self.assertIn('Gebetstafel öffnen', [w.get_label() for w in children if isinstance(w, Gtk.Button)])
            countries = next(w for w in children if isinstance(w, Gtk.ComboBoxText) and w.get_accessible().get_name() == 'Land')
            countries.set_active_id('germany')
            self.assertEqual(countries.get_active_text(), 'Deutschland')
            win.destroy()
            self.assertEqual(prayer_bar.caption({}), 'Gebetszeiten nicht verfügbar')

    @separate_application
    def test_settings_board_and_dialog(self):
        import ui_language as ui
        import view
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp), patch.object(ui, 'LANGUAGE', 'de'):
            app = view.make_application(lambda: {'available': False, 'clock': '12:00:00', 'date': '2026-11-28'})
            app.register(None)
            app.activate()
            win = app.get_active_window()
            try:
                children = list(widgets(win))
                labels = [w.get_text() for w in children if isinstance(w, Gtk.Label)]
                for expected in ['Standort', 'Verbleibend', 'Uhrzeit', 'الْوَقْت', 'Sa, 28. Nov 2026']:
                    self.assertIn(expected, labels)
                selector = next(w for w in children if isinstance(w, Gtk.ComboBoxText) and w.get_accessible().get_name() == 'Oberflächensprache')
                self.assertEqual(selector.get_active_id(), 'de')
                selector.set_active_id('en')
                self.assertEqual(ui.preference_path().read_text(), '"en"')
                next(w for w in children if isinstance(w, Gtk.Button) and w.get_label() == 'Farben und Wüstenstil').clicked()
                dialog = next(w for w in Gtk.Window.list_toplevels() if isinstance(w, Gtk.Dialog) and w.get_title() == 'Farben und Wüstenstil')
                self.assertIn('Hintergrund', [w.get_text() for w in widgets(dialog) if isinstance(w, Gtk.Label)])
                dialog.destroy()
            finally:
                win.destroy()
