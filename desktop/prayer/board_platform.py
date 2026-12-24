"""Select desktop roles using the actual GTK display, before mapping."""
import os
import subprocess


def native_x11(display_type, env):
    return (display_type == 'GdkX11Display' and not env.get('WAYLAND_DISPLAY')
            and env.get('XDG_SESSION_TYPE', '').lower() != 'wayland')


def backend(display):
    kind = display.__gtype__.name
    if native_x11(kind, os.environ):
        return 'x11', None
    if kind == 'GdkWaylandDisplay':
        try:
            import gi
            gi.require_version('GtkLayerShell', '0.1')
            from gi.repository import GtkLayerShell as layer
            if layer.is_supported():
                return 'layer', layer
        except (ImportError, ValueError, AttributeError):
            pass
    return 'window', None


def wallpaper_supported(win, mode):
    if mode != 'x11':
        return mode == 'layer'
    from gi.repository import Gdk
    hint = Gdk.Atom.intern('_NET_WM_WINDOW_TYPE_DESKTOP', False)
    return win.get_screen().supports_net_wm_hint(hint)


def configure(win, role, mode, layer):
    from gi.repository import Gdk
    wall = role == 'wall'
    if mode == 'window':
        if wall:
            raise RuntimeError('No safe wallpaper layer; use --bar or the normal board.')
        return
    win.set_decorated(False)
    win.set_focus_on_map(False)
    if mode == 'layer':
        layer.init_for_window(win)
        layer.set_namespace(win, 'arch-prayer-' + role)
        layer.set_layer(win, layer.Layer.BACKGROUND if wall else layer.Layer.TOP)
        layer.set_exclusive_zone(win, -1 if wall else 0)
        layer.set_keyboard_mode(win, layer.KeyboardMode.NONE)
        for edge in (layer.Edge.TOP, layer.Edge.LEFT, layer.Edge.RIGHT, layer.Edge.BOTTOM):
            layer.set_anchor(win, edge, wall or edge == layer.Edge.TOP)
    else:
        win.set_type_hint(Gdk.WindowTypeHint.DESKTOP if wall else Gdk.WindowTypeHint.DOCK)
        (win.set_keep_below if wall else win.set_keep_above)(True)
        win.set_skip_taskbar_hint(True)
        win.set_skip_pager_hint(True)
        win.stick()
    if wall:
        win.set_accept_focus(False)
        win.connect('realize', lambda w: w.get_window().set_pass_through(True))


def restack_bspwm(win):
    from gi.repository import GdkX11
    try:
        ids = subprocess.check_output(['xdotool','search','--classname','^root$'], text=True, stderr=subprocess.DEVNULL, timeout=1)
        for xid in ids.split():
            name = subprocess.check_output(['xprop','-id',xid,'WM_CLASS'], text=True, timeout=1)
            if name.strip().endswith('"root", "Bspwm"'):
                sibling = GdkX11.X11Window.foreign_new_for_display(win.get_display(), int(xid))
                if sibling:
                    win.get_window().restack(sibling, True)
                break
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return False
