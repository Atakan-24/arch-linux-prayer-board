"""Run on a disposable display/profile: python tests/smoke_bar.py [x11|layer|window]."""
import os
import sys
from pathlib import Path
sys.path.insert(0, os.environ.get('BOARD_TEST_APP') or str(Path(__file__).resolve().parents[1]/'app'))
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib
from board_platform import backend
from prayer_bar import run

if __name__ == '__main__':
    expected = sys.argv[1]
    passed = []
    def check():
        win, = [w for w in Gtk.Window.list_toplevels() if w.get_title() == 'Prayer time bar']
        try:
            mode, layer = backend(win.get_display())
            assert mode == expected
            toggle, menu = win.get_child().get_children()
            assert not menu.get_visible() and toggle.get_child().get_text() == 'Fajr · 04:12\n00:01:01'
            toggle.clicked()
            assert menu.get_visible() and '04:12' in menu.get_children()[0].get_text()
            def apply():
                dialog, = [w for w in Gtk.Window.list_toplevels() if isinstance(w,Gtk.Dialog) and w.get_visible()]
                grid = dialog.get_content_area().get_children()[0]
                grid.get_child_at(1,0).set_active_id('above')
                if mode != 'window':
                    grid.get_child_at(1,4).set_active_id('free')
                    grid.get_child_at(1,5).set_active_id('0')
                    grid.get_child_at(1,6).set_value(26)
                row=8 if mode!='window' else 4
                grid.get_child_at(1,row).set_active(True)
                grid.get_child_at(1,row+2).set_value(125)
                preview=grid.get_child_at(0,row+4 if mode!='window' else row+5).get_child()
                assert preview.get_text()=='12:34\n00:01:01\nFajr · 04:12', preview.get_text()
                assert toggle.get_child().get_text()=='Fajr · 04:12\n00:01:01'
                dialog.response(Gtk.ResponseType.OK)
                return False
            GLib.idle_add(apply)
            menu.get_children()[1].clicked()
            assert toggle.get_child().get_text() == '12:34\n00:01:01\nFajr · 04:12'
            assert not menu.get_visible()
            def moved():
                try:
                    if layer:
                        assert layer.get_anchor(win, layer.Edge.LEFT) and layer.get_layer(win) == layer.Layer.TOP
                        assert layer.get_margin(win, layer.Edge.LEFT) == 26
                    elif mode == 'x11':
                        from gi.repository import GdkX11
                        import subprocess
                        xid = GdkX11.X11Window.get_xid(win.get_window())
                        props = subprocess.check_output(['xprop', '-id', str(xid), '_NET_WM_WINDOW_TYPE', '_NET_WM_STATE'], text=True)
                        assert '_NET_WM_WINDOW_TYPE_DOCK' in props, props
                        geo = win.get_display().get_monitor(0).get_workarea()
                        assert abs(win.get_position()[0] - geo.x - 26) < 3, win.get_position()
                    passed.append(True)
                finally:
                    win.destroy()
                return False
            GLib.timeout_add(400, moved)
        except BaseException:
            win.destroy()
            raise
        return False
    GLib.timeout_add(450, check)
    run(lambda: {'clock':'12:34:56','rows':[('Fajr','04:12')], 'next_label':'Fajr','next_time':'04:12','remaining':61})
    assert passed
    print(expected, 'bar mapped, dropdown and move verified')
