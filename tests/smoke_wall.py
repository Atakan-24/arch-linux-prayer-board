"""Exercise the actual wallpaper on an isolated compositor or X display."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'app'))
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib
from board_platform import backend
from view import make_application

if __name__ == '__main__':
    app = make_application(lambda: {}, wall=True)
    passed = []
    def check():
        w = app.get_active_window()
        try:
            mode, layer = backend(w.get_display())
            assert mode == 'layer' and layer.get_layer(w) == layer.Layer.BACKGROUND
            assert w.get_mapped() and w.get_window().get_pass_through()
            assert all(layer.get_anchor(w, edge) for edge in (layer.Edge.LEFT, layer.Edge.RIGHT, layer.Edge.TOP, layer.Edge.BOTTOM))
            app.activate()
            assert w.get_window().get_pass_through()
            passed.append(True)
        finally:
            app.quit()
        return False
    GLib.timeout_add(800, check)
    app.run(sys.argv[:1])
    assert passed
    print('Wallpaper mapped on background layer; input passes through after reactivation')
