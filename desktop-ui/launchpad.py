"""Optional GTK launchpad and session dock using GLib desktop entries."""
import argparse
import os
import signal
import subprocess
import sys

import gi

gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, Gio, GLib


def catalog():
    return {app.get_id(): app for app in sorted(Gio.AppInfo.get_all(), key=lambda a: a.get_display_name().casefold())
            if app.get_id() and app.should_show()}


def categories(app):
    return (app.get_categories() or '').strip(';').split(';') if hasattr(app, 'get_categories') else []


def matches(app, query, category):
    text = ' '.join([app.get_display_name(), app.get_description() or '', app.get_id(), *categories(app)]).casefold()
    return all(word in text for word in query.casefold().split()) and (category == 'All' or category in categories(app))


class Launcher:
    def __init__(self, args):
        self.args = args
        self.apps = catalog()
        self.pins = list(dict.fromkeys(app for app in args.pin if app in self.apps))
        self.screen = None
        self.dock_buttons = {}
        self.dock_xid = None
        if not args.launchpad_only:
            gi.require_version('Wnck', '3.0')
            from gi.repository import Wnck
            self.handle = Wnck.Handle.new(Wnck.ClientType.PAGER)
            self.screen = self.handle.get_default_screen()
            self.screen.force_update()
            if (self.screen.get_window_manager_name() or '').casefold() != 'bspwm':
                raise ValueError('Dock currently requires bspwm; use --launchpad-only on other desktops')
            self.monitor = subprocess.check_output(['bspc', 'query', '-M', '-m', 'focused'], text=True, timeout=3).strip()
            self.initial_padding = self.padding()
            self.reserved_padding = None
            for event in ('window-opened', 'window-closed', 'active-window-changed', 'active-workspace-changed'):
                self.screen.connect(event, self.update_status)
        self.dock = Gtk.Window()
        self.dock.set_title('Desert Matrix dock')
        self.dock.set_accept_focus(False)
        self.dock.set_focus_on_map(False)
        self.dock.set_decorated(False)
        self.dock.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.dock.set_skip_taskbar_hint(True)
        self.dock.set_skip_pager_hint(True)
        self.dock.set_keep_above(True)
        self.dock.stick()
        self.dock_box = Gtk.Box(spacing=6, margin=6)
        self.dock.add(self.dock_box)
        self.window = Gtk.Window(title='Desert Matrix launchpad')
        self.window.set_default_size(640, 480)
        self.window.connect('delete-event', self.hide)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=16)
        self.window.add(body)
        body.pack_start(Gtk.Label(label='DESERT MATRIX   /   APPLICATIONS', xalign=0), False, False, 0)
        self.search = Gtk.SearchEntry(placeholder_text='Search installed applications')
        body.pack_start(self.search, False, False, 0)
        self.filter = Gtk.ComboBoxText()
        for category in ['All', 'Pinned', *sorted({c for app in self.apps.values() for c in categories(app) if c})]:
            self.filter.append_text(category)
        self.filter.set_active(0)
        body.pack_start(self.filter, False, False, 0)
        scroll = Gtk.ScrolledWindow()
        self.rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        scroll.add(self.rows)
        body.pack_start(scroll, True, True, 0)
        self.status = Gtk.Label(xalign=0)
        body.pack_start(self.status, False, False, 0)
        self.search.connect('search-changed', self.refresh)
        self.filter.connect('changed', self.refresh)
        self.search.connect('activate', self.open_first)
        self.window.connect('key-press-event', self.key)
        css = Gtk.CssProvider()
        css.load_from_data(b'window, viewport, list, box, menu, menuitem {background: #14110e; color: #f3dfbd;} button, entry, combobox {background: #211910; color: #f3dfbd; border-color: #5a4530;} button:hover, menuitem:hover {background: #5a4530; color: #fff1d7;}')
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.refresh_dock()
        self.refresh()

    def hide(self, *_):
        if self.args.launchpad_only:
            Gtk.main_quit()
        else:
            self.window.hide()
        return True

    def key(self, _window, event):
        if event.keyval == Gdk.KEY_Escape:
            return self.hide()
        return False

    def show(self, *_):
        self.window.show_all()
        self.window.present()
        self.search.grab_focus()

    def launch(self, _button, app_id):
        try:
            context = Gdk.Display.get_default().get_app_launch_context()
            if not self.apps[app_id].launch([], context):
                raise ValueError('Application did not launch')
            self.status.set_text('')
            self.hide()
        except (GLib.Error, ValueError) as exc:
            self.status.set_text(str(exc))
            self.show()

    def windows(self, app_id):
        if self.screen is None:
            return []
        app = self.apps[app_id]
        wm_class = app.get_startup_wm_class() if hasattr(app, 'get_startup_wm_class') else None
        # Do not guess from executable names or window titles: ambiguous classes
        # must not give an application control over someone else's windows.
        if not wm_class or sum(1 for other in self.apps.values() if hasattr(other, 'get_startup_wm_class') and (other.get_startup_wm_class() or '').casefold() == wm_class.casefold()) != 1:
            return []
        return [window for window in self.screen.get_windows()
                if wm_class.casefold() in ((window.get_class_group_name() or '').casefold(), (window.get_class_instance_name() or '').casefold())]

    def update_status(self, *_):
        for app_id, button in self.dock_buttons.items():
            count = len(self.windows(app_id))
            button.set_label(('● ' if count else '') + self.apps[app_id].get_display_name())
            button.set_tooltip_text(f'{count} matched window(s)' if count else 'No matched window (or unknown application class)')

    def focus_window(self, window):
        self.bspwm_node(window, '-g', 'hidden=off', '-f')

    def bspwm_node(self, window, *args):
        try:
            subprocess.run(['bspc', 'node', hex(window.get_xid()), *args], check=True, timeout=3)
        except (OSError, subprocess.SubprocessError) as exc:
            self.status.set_text(str(exc))
            self.show()


    def dock_click(self, button, app_id):
        windows = self.windows(app_id)
        if windows:
            self.focus_window(windows[0])
        else:
            self.launch(button, app_id)

    def context_menu(self, _button, event, app_id):
        if event.button != 3 or self.screen is None:
            return False
        menu = Gtk.Menu()
        def item(parent, label, callback):
            entry = Gtk.MenuItem(label=label)
            entry.connect('activate', lambda *_: callback())
            parent.append(entry)
            return entry
        item(menu, 'Launch new window', lambda: self.launch(None, app_id))
        for window in self.windows(app_id):
            submenu = Gtk.Menu()
            entry = Gtk.MenuItem(label=window.get_name())
            menu.append(entry)
            entry.set_submenu(submenu)
            item(submenu, 'Focus / restore', lambda w=window: self.focus_window(w))
            item(submenu, 'Minimize', lambda w=window: self.bspwm_node(w, '-g', 'hidden=on'))
            move = Gtk.Menu()
            move_item = Gtk.MenuItem(label='Move to workspace')
            submenu.append(move_item)
            move_item.set_submenu(move)
            for workspace in self.screen.get_workspaces():
                item(move, workspace.get_name(), lambda w=window, ws=workspace: w.move_to_workspace(ws))
            item(submenu, 'Close normally', lambda w=window: w.close(Gtk.get_current_event_time()))
        item(menu, 'Unpin', lambda: self.toggle_pin(None, app_id))
        menu.show_all()
        menu.popup_at_pointer(event)
        return True

    def visible(self):
        category = self.filter.get_active_text()
        return [app_id for app_id, app in self.apps.items()
                if (category != 'Pinned' or app_id in self.pins) and matches(app, self.search.get_text(), 'All' if category == 'Pinned' else category)]

    def open_first(self, *_):
        visible = self.visible()
        if visible:
            self.launch(None, visible[0])

    def toggle_pin(self, _button, app_id):
        if app_id in self.pins:
            self.pins.remove(app_id)
        else:
            self.pins.append(app_id)
        self.refresh_dock()
        self.refresh()

    def refresh(self, *_):
        for child in self.rows.get_children():
            child.destroy()
        for app_id in self.visible():
            app = self.apps[app_id]
            row = Gtk.Box(spacing=8)
            launch = Gtk.Button(label=app.get_display_name())
            if app.get_icon():
                launch.set_image(Gtk.Image.new_from_gicon(app.get_icon(), Gtk.IconSize.BUTTON))
                launch.set_always_show_image(True)
            launch.connect('clicked', self.launch, app_id)
            row.pack_start(launch, True, True, 0)
            pin = Gtk.Button(label='Unpin' if app_id in self.pins else 'Pin')
            pin.connect('clicked', self.toggle_pin, app_id)
            row.pack_end(pin, False, False, 0)
            self.rows.pack_start(row, False, False, 0)
        self.rows.show_all()

    def refresh_dock(self):
        self.dock_buttons.clear()
        for child in self.dock_box.get_children():
            child.destroy()
        button = Gtk.Button(label='◈ Apps')
        button.connect('clicked', self.show)
        self.dock_box.pack_start(button, False, False, 0)
        for app_id in self.pins:
            app = self.apps[app_id]
            button = Gtk.Button(label=app.get_display_name())
            if app.get_icon():
                button.set_image(Gtk.Image.new_from_gicon(app.get_icon(), Gtk.IconSize.LARGE_TOOLBAR))
                button.set_always_show_image(True)
            button.connect('clicked', self.dock_click, app_id)
            button.connect('button-press-event', self.context_menu, app_id)
            self.dock_buttons[app_id] = button
            self.dock_box.pack_start(button, False, False, 0)
        self.update_status()
        if not self.args.launchpad_only:
            self.dock_box.show_all()
            preferred = self.dock_box.get_preferred_size()[1]
            width, height = preferred.width, preferred.height
            self.dock.resize(width, height)
            root = Gdk.get_default_root_window()
            x = max(0, (root.get_width() - width) // 2)
            y = max(0, root.get_height() - height - max(self.args.bottom_offset, self.initial_padding))
            self.dock.move(x, y)
            # Reserve space using standard X11 struts, without modifying WM config.
            from gi.repository import GdkX11
            self.dock.realize()
            self.dock_xid = GdkX11.X11Window.get_xid(self.dock.get_window())
            bottom = root.get_height() - y
            display = Gdk.Display.get_default()
            display.sync()
            self.strut(bottom, x, min(root.get_width() - 1, x + width - 1))
            self.reserved_padding = bottom
            self.dock.show_all()

    def strut(self, bottom, start, end):
        assert self.dock_xid is not None
        for prop, value in [('_NET_WM_STRUT', f'0, 0, 0, {bottom}'),
                            ('_NET_WM_STRUT_PARTIAL', f'0, 0, 0, {bottom}, 0, 0, 0, 0, 0, 0, {start}, {end}')]:
            subprocess.run(['xprop', '-id', hex(self.dock_xid), '-f', prop, '32c', '-set', prop, value], check=True, timeout=3)

    def padding(self):
        return int(subprocess.check_output(['bspc', 'config', '-m', self.monitor, 'bottom_padding'], text=True, timeout=3))

    def stop(self):
        if self.dock_xid is not None:
            self.dock.hide()
            # bspwm retains the largest strut after its window disappears.
            # Restore only the runtime padding this dock set, not a later edit.
            try:
                if self.padding() == self.reserved_padding:
                    subprocess.run(['bspc', 'config', '-m', self.monitor, 'bottom_padding', str(self.initial_padding)], check=True, timeout=3)
            except (OSError, subprocess.SubprocessError) as exc:
                print(f'Dock padding restoration failed: {exc}', file=sys.stderr)
        Gtk.main_quit()
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launchpad-only', action='store_true')
    parser.add_argument('--pin', action='append', default=[], metavar='DESKTOP_ID')
    parser.add_argument('--bottom-offset', type=int, default=48)
    args = parser.parse_args()
    if not Gtk.init_check()[0]:
        parser.error('GTK display unavailable')
    if not args.launchpad_only and (os.environ.get('XDG_SESSION_TYPE') == 'wayland' or not os.environ.get('DISPLAY') or Gdk.Display.get_default().get_n_monitors() != 1 or Gdk.get_default_root_window() is None):
        parser.error('Dock preview requires single-monitor X11')
    if not 0 <= args.bottom_offset <= 500:
        parser.error('Bottom offset must be 0–500 pixels')
    try:
        launcher = Launcher(args)
    except (ImportError, ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    if args.launchpad_only:
        launcher.show()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, launcher.stop)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, launcher.stop)
    Gtk.main()
    return 0


if __name__ == '__main__':
    sys.exit(main())
