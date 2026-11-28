"""Compact prayer timetable, independent of the full board's rendering loop."""
from pathlib import Path
import os
import sys
import subprocess
from board_platform import backend, configure
from ui_language import prayer_name, tr, watch_preference


def caption(snap):
    if snap.get('next_label') and snap.get('next_time'):
        return f"{prayer_name(snap['next_label'])} · {snap['next_time']}"
    return tr('No next prayer confirmed' if snap.get('rows') else 'Prayer times unavailable')


def run(source):
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk, GLib
    app = Gtk.Application(application_id='io.github.archprayerboard.Bar')

    def activate(app):
        if app.get_active_window():
            return
        win = Gtk.ApplicationWindow(application=app, title=tr('Prayer time bar'))
        mode, layer = backend(win.get_display())
        configure(win, 'bar', mode, layer)
        win.set_resizable(False)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        win.add(body)
        toggle = Gtk.ToggleButton()
        body.add(toggle)
        menu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        menu.set_border_width(4)
        body.add(menu)
        rows = Gtk.Label()
        menu.add(rows)
        path = Path(os.getenv('XDG_CONFIG_HOME') or Path.home()/'.config')/'arch-prayer-board'/'bar-position'
        try:
            left = path.read_text().strip() == 'left'
        except OSError:
            left = False

        def position(*_):
            if mode == 'layer':
                layer.set_anchor(win, layer.Edge.LEFT, left)
                layer.set_margin(win, layer.Edge.TOP, 6)
                layer.set_margin(win, layer.Edge.LEFT, 6 if left else 0)
            elif mode == 'x11':
                display = win.get_display()
                monitor = display.get_primary_monitor() or display.get_monitor(0)
                if monitor:
                    area = monitor.get_workarea()
                    win.move(area.x + (6 if left else max(0, (area.width-win.get_size()[0])//2)), area.y+6)

        def action(label, callback):
            button = Gtk.Button(label=tr(label))
            button.connect('clicked', callback)
            menu.add(button)

        def move(button):
            nonlocal left
            left = not left
            position()
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('left' if left else 'center')
            except OSError as exc:
                print(exc, file=sys.stderr)
            button.set_label(tr('Move to top center' if left else 'Move to upper left'))
            toggle.set_active(False)

        if mode != 'window':
            action('Move to top center' if left else 'Move to upper left', move)
        def open_board(*_):
            toggle.set_active(False)
            subprocess.Popen([sys.executable,str(Path(__file__).with_name('view.py'))])
        action('Open board', open_board)
        action('Close bar', lambda *_: win.destroy())
        def update():
            try:
                snap = source()
            except (ValueError, OSError, KeyError, TypeError):
                snap = {}
            toggle.set_label(caption(snap) + (' ▴' if toggle.get_active() else ' ▾'))
            rows.set_text('\n'.join(f'{prayer_name(name)}   {tm}' for name, tm in snap.get('rows', [])) or tr('No confirmed timetable'))
            return True
        def disclose(*_):
            menu.set_visible(toggle.get_active())
            update()
        toggle.connect('toggled', disclose)
        update()
        win.connect('size-allocate', position)
        if mode == 'x11':
            screen = win.get_screen()
            monitor_handler = screen.connect('monitors-changed', position)
            win.connect('destroy', lambda *_: screen.disconnect(monitor_handler))
        position()
        win.show_all()
        menu.hide()
        watch_preference(GLib)
        timer = GLib.timeout_add_seconds(1, update)
        win.connect('destroy', lambda *_: GLib.source_remove(timer))
    app.connect('activate', activate)
    return app.run(sys.argv[:1])
