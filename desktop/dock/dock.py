"""Desert Matrix dock: open apps in the middle of the bottom bar (bspwm/X11).

Left click: focus the app, cycle its windows, or launch it.
Middle click: new window. Right click: menu. Wheel: cycle windows.
Settings: ~/.config/desert-matrix/dock.json
"""
import configparser
import fcntl
import json
import math
import os
import random
import shlex
import signal
import sys
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Wnck", "3.0")
gi.require_version("PangoCairo", "1.0")
import cairo  # noqa: E402
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, PangoCairo, Wnck  # noqa: E402

HOME = Path.home()
CONFIG = HOME / ".config/desert-matrix/dock.json"
SIZING = HOME / ".config/bspwm/bars/bar05/dm-sizing.ini"
DEFAULTS = {
    "pinned": ["desert-matrix-quran.desktop"],
    "names": {"desert-matrix-quran.desktop": "Quran"},
    "icons": {"desert-matrix-quran.desktop": str(Path(__file__).with_name("quran.svg"))},
    "icon_theme": "Papirus-Dark",
    "icon_size": 32,
    "zoom": 1.95,
    "max_width": 760,
    "effects": True,
}
HEADROOM = 120          # Room above the bar for zoomed icons and names
GAP = 10
REACH = 105             # Reach of the zoom in pixels
GOLD = (0.945, 0.812, 0.596)
SAND = (0.847, 0.714, 0.592)
DARK = (0.082, 0.071, 0.059)
DIGITS = "٠١٢٣٤٥٦٧٨٩"
CSS = b"""
menu {background:#15110d;border:1px solid #896c48;padding:5px;border-radius:0}
menuitem {padding:7px 14px;color:#f3dfbd;border-radius:5px}
menuitem:hover {background:#493820;color:#ffe9c4}
menuitem:disabled {color:#a88a66}
menu separator {background:#4a3a28;min-height:1px;margin:4px 6px}
"""


def load_config():
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(CONFIG.read_text()))
    except (OSError, ValueError):
        pass
    return cfg


def save_config(cfg):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=1))
    os.replace(tmp, CONFIG)


def bar_height():
    parser = configparser.ConfigParser()
    parser.read(SIZING)
    return parser.getint("dmstyle", "bottom", fallback=46)


def run(*args):
    GLib.spawn_async(list(args), flags=GLib.SpawnFlags.SEARCH_PATH)


def bspc(win, *args):
    run("bspc", "node", hex(win.get_xid()), *args)


class Catalog:
    """Matches window classes with installed programs."""

    def __init__(self):
        self.load()
        self.monitor = Gio.AppInfoMonitor.get()
        self.monitor.connect("changed", lambda *_: self.load())

    def load(self):
        self.by_id, wm, ids, execs = {}, {}, {}, {}
        for app in Gio.AppInfo.get_all():
            aid = app.get_id()
            if not aid:
                continue
            self.by_id[aid] = app
            stem = aid.removesuffix(".desktop").lower()
            ids.setdefault(stem, aid)
            ids.setdefault(stem.split(".")[-1], aid)
            if app.get_startup_wm_class():
                wm.setdefault(app.get_startup_wm_class().lower(), aid)
            try:
                tokens = shlex.split(app.get_commandline() or "")
            except ValueError:
                tokens = []
            script = [t for t in tokens if t.endswith(".py")]
            for token in tokens[:1] + script[:1]:
                execs.setdefault(os.path.basename(token).lower(), aid)
        self.tables = (wm, ids, execs)

    def find(self, win):
        names = [n.lower() for n in (win.get_class_group_name(), win.get_class_instance_name()) if n]
        for table in self.tables:
            for name in names:
                if name in table:
                    return table[name]
        return None


class Item:
    def __init__(self, key, app):
        self.key, self.app, self.windows = key, app, []
        self.name, self.surface = key, None
        self.presence, self.alive = 0.0, True   # fade in and out, 0..1
        self.bounce = 0.0                        # start time of the bounce
        self.x = self.size = 0.0


class Dock(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.POPUP, title="Desert Matrix Dock")
        self.cfg, self.catalog = load_config(), Catalog()
        self.bar = bar_height()
        self.items, self.sparks = [], []
        self.pointer, self.amp, self.hover, self.menu = None, 0.0, None, None
        self.ticking, self.stamp, self.pending = 0, 0.0, 0
        self.first = True
        self.set_wmclass("desert-matrix-dock", "Desert-matrix-dock")
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_accept_focus(False)
        self.set_app_paintable(True)
        visual = self.get_screen().get_rgba_visual()
        self.alpha = bool(visual and self.get_screen().is_composited())
        if visual:
            self.set_visual(visual)
        self.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK
                        | Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.BUTTON_PRESS_MASK
                        | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.SCROLL_MASK)
        self.connect("draw", self.on_draw)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("enter-notify-event", self.on_motion)
        self.connect("leave-notify-event", self.on_leave)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", self.on_release)
        self.connect("scroll-event", self.on_scroll)
        self.get_screen().connect("monitors-changed", lambda *_: self.place())
        self.get_screen().connect("size-changed", lambda *_: self.place())

        Wnck.set_client_type(Wnck.ClientType.PAGER)
        Wnck.set_default_icon_size(96)
        self.wnck = Wnck.Screen.get_default()
        self.wnck.force_update()
        for name in ("window-opened", "window-closed", "active-window-changed",
                     "active-workspace-changed"):
            self.wnck.connect(name, self.queue)
        self.wnck.connect("window-opened", lambda _, w: self.watch(w))
        for win in self.wnck.get_windows():
            self.watch(win)
        self.place()
        self.refresh()

    # ---------- windows and apps ----------
    def watch(self, win):
        for name in ("state-changed", "name-changed", "icon-changed", "geometry-changed",
                     "class-changed"):
            win.connect(name, self.queue)

    def queue(self, *_):
        if not self.pending:
            self.pending = GLib.timeout_add(60, self.refresh)

    def place(self):
        display = Gdk.Display.get_default()
        self.geo = (display.get_primary_monitor() or display.get_monitor(0)).get_geometry()
        self.w = min(self.geo.width, self.cfg["max_width"] + 260)
        self.h = self.bar + HEADROOM
        self.set_size_request(self.w, self.h)
        self.resize(self.w, self.h)
        self.move(self.geo.x + (self.geo.width - self.w) // 2, self.geo.y + self.geo.height - self.h)

    def covered(self):
        """Hide the dock when the visible workspace has a full screen window."""
        space = self.wnck.get_active_workspace()
        for win in self.wnck.get_windows():
            if win.get_window_type() not in (Wnck.WindowType.NORMAL, Wnck.WindowType.DIALOG):
                continue
            if win.is_minimized() or not (space and win.is_visible_on_workspace(space)):
                continue
            _, y, width, height = win.get_geometry()
            if win.is_fullscreen() or (width >= self.geo.width
                                       and y + height >= self.geo.y + self.geo.height):
                return True
        return False

    def refresh(self):
        self.pending = 0
        groups = {}
        for win in self.wnck.get_windows():
            if win.is_skip_tasklist() or win.get_window_type() not in (
                    Wnck.WindowType.NORMAL, Wnck.WindowType.DIALOG, Wnck.WindowType.UTILITY):
                continue
            key = self.catalog.find(win) or win.get_class_group_name() or str(win.get_xid())
            groups.setdefault(key, []).append(win)
        have = {i.key: i for i in self.items}
        wanted = [k for k in self.cfg["pinned"] if k in self.catalog.by_id or k in groups]
        wanted += [i.key for i in self.items if i.key in groups and i.key not in wanted]
        wanted += [k for k in groups if k not in wanted]
        for key in wanted:
            item = have.get(key)
            if item is None:
                item = Item(key, self.catalog.by_id.get(key))
                item.presence = 1.0 if self.first else 0.0
                self.items.append(item)
            old = {w.get_xid() for w in item.windows}
            item.windows = sorted(groups.get(key, []), key=lambda w: w.get_xid())
            item.alive = True
            if not self.first and any(w.get_xid() not in old for w in item.windows):
                item.bounce = item.bounce or time.monotonic()
                self.burst(item)
            self.dress(item)
        for item in self.items:
            if item.key not in wanted:
                item.alive, item.windows = False, []
        # Pinned apps first, in a fixed order
        rank = {k: n for n, k in enumerate(self.cfg["pinned"])}
        self.items.sort(key=lambda i: rank.get(i.key, len(rank)))
        self.first = False
        if self.covered():
            self.hide()
        elif not self.get_visible():
            self.show_all()
            self.place()
        self.layout()
        self.shape()
        self.animate()
        return False

    def dress(self, item):
        win = item.windows[0] if item.windows else None
        label = self.cfg["names"].get(item.key) or (item.app and item.app.get_display_name()) \
            or (win and win.get_class_group_name()) or item.key
        item.name = label.removesuffix(".py")
        if item.surface is None or (item.app is None and win):
            pix = self.icon(item, win)
            if pix:
                item.surface = Gdk.cairo_surface_create_from_pixbuf(pix, 1, None)

    def icon(self, item, win):
        size = 96
        own = self.cfg["icons"].get(item.key)
        theme = Gtk.IconTheme.get_default()
        try:
            if own and os.path.exists(own):
                return GdkPixbuf.Pixbuf.new_from_file_at_size(own, size, size)
            gicon = item.app.get_icon() if item.app else None
            info = gicon and theme.lookup_by_gicon(gicon, size, Gtk.IconLookupFlags.FORCE_SIZE)
            if info:
                return info.load_icon()
        except GLib.Error:
            pass
        if win and not win.get_icon_is_fallback():
            return win.get_icon().scale_simple(size, size, GdkPixbuf.InterpType.BILINEAR)
        try:
            return theme.load_icon("application-x-executable", size, Gtk.IconLookupFlags.FORCE_SIZE)
        except GLib.Error:
            return None

    # ---------- geometry ----------
    def layout(self):
        base = self.cfg["icon_size"]
        slots = [(base + GAP) * i.presence for i in self.items]
        total = sum(slots)
        fit = min(1.0, self.cfg["max_width"] / total) if total else 1.0
        slots = [s * fit for s in slots]
        total *= fit
        start = (self.w - total) / 2
        self.rest = (start, total)
        grown, scales, x = [], [], start
        for slot in slots:
            dist = abs((self.pointer if self.pointer is not None else -9999) - (x + slot / 2))
            wave = math.cos(math.pi / 2 * dist / REACH) ** 2 if dist < REACH else 0.0
            scale = 1 + (self.cfg["zoom"] - 1) * wave * self.amp
            scales.append(scale)
            grown.append(slot * scale)
            x += slot
        # The point under the pointer stays there while zooming.
        shift = (total - sum(grown)) / 2
        if self.pointer is not None and total:
            x, gx, at = start, start, min(max(self.pointer, start), start + total)
            for slot, big in zip(slots, grown):
                if at <= x + slot or slot is slots[-1]:
                    shift = at - (gx + (at - x) / slot * big if slot else gx)
                    break
                x, gx = x + slot, gx + big
        x = start + shift
        for item, big, scale in zip(self.items, grown, scales):
            item.x, item.size = x + big / 2, base * scale * fit * item.presence
            item.slot = big
            x += big
        self.span = (start + shift, sum(grown))

    def shape(self):
        """Only the dock itself takes clicks, the rest lets them through."""
        if not self.get_realized():
            return
        left = min(self.rest[0], self.span[0]) - 8
        right = max(sum(self.rest), sum(self.span)) + 8
        top = self.h - self.bar
        if self.amp > 0.05:
            top -= int(self.cfg["icon_size"] * (self.cfg["zoom"] - 1)) + 4
        region = cairo.Region(cairo.RectangleInt(int(left), int(top), int(right - left),
                                                 int(self.h - top)))
        self.input_shape_combine_region(region)
        if not self.alpha:
            self.shape_combine_region(region)

    def at(self, x):
        for item in self.items:
            if item.alive and abs(x - item.x) <= item.slot / 2:
                return item
        return None

    # ---------- Animation ----------
    def animate(self):
        if not self.ticking and self.get_visible():
            self.stamp = time.monotonic()
            self.ticking = self.add_tick_callback(self.tick)
        self.queue_draw()

    def tick(self, *_):
        now = time.monotonic()
        dt, self.stamp = min(0.05, now - self.stamp), now
        goal = 1.0 if self.pointer is not None or self.menu else 0.0
        self.amp += (goal - self.amp) * min(1, dt * 14)
        busy = abs(goal - self.amp) > 0.004
        if not busy:
            self.amp = goal
        for item in self.items:
            goal = 1.0 if item.alive else 0.0
            if item.presence != goal:
                step = dt / 0.28
                item.presence = min(goal, item.presence + step) if goal else max(0.0, item.presence - step)
                busy = True
            if item.bounce:
                busy = True
                if now - item.bounce > 0.95:
                    item.bounce = 0.0
        self.items = [i for i in self.items if i.alive or i.presence > 0]
        self.sparks = [s for s in self.sparks if now - s["t"] < s["life"]]
        busy = busy or bool(self.sparks)
        self.layout()
        self.shape()
        self.queue_draw()
        if not busy:
            self.ticking = 0
        return busy

    def burst(self, item):
        if not self.cfg["effects"]:
            return
        now = time.monotonic()
        for _ in range(16):
            self.sparks.append({"item": item, "t": now + random.uniform(0, 0.15),
                                "life": random.uniform(0.5, 1.0), "vx": random.uniform(-55, 55),
                                "vy": random.uniform(60, 130), "c": random.choice(DIGITS),
                                "s": random.uniform(9, 15)})

    def on_draw(self, _, c):
        now = time.monotonic()
        c.set_operator(cairo.OPERATOR_SOURCE)
        c.set_source_rgba(0, 0, 0, 0)
        c.paint()
        c.set_operator(cairo.OPERATOR_OVER)
        if not self.items:
            return True
        top = self.h - self.bar
        left = min(self.rest[0], self.span[0]) - 8
        width = max(sum(self.rest), sum(self.span)) + 8 - left
        self.round(c, left, top + 2, width, self.bar - 4, 11)
        c.set_source_rgb(*DARK)
        c.fill_preserve()
        c.set_source_rgba(*SAND, 0.28 + 0.4 * self.amp)
        c.set_line_width(1)
        c.stroke()
        active = self.wnck.get_active_window()
        active = active.get_xid() if active else 0
        for item in self.items:
            self.draw_item(c, item, now, active)
        for s in self.sparks:
            age = now - s["t"]
            if age < 0:
                continue
            p = age / s["life"]
            self.text(c, s["c"], s["item"].x + s["vx"] * p, top + 8 - s["vy"] * (1 - (1 - p) ** 2),
                      s["s"], GOLD, 1 - p, "Amiri Bold")
        if self.hover and self.hover.alive and self.amp > 0.3 and not self.menu:
            self.bubble(c, self.hover)
        return True

    def draw_item(self, c, item, now, active):
        if item.size < 1:
            return
        base = self.h - 10
        lift = 0.0
        if item.bounce:
            t = now - item.bounce
            lift = abs(math.sin(t / 0.95 * math.pi * 2)) * 26 * max(0, 1 - t / 0.95)
        y = base - item.size - lift
        focused = any(w.get_xid() == active for w in item.windows)
        if item is self.hover and self.amp > 0.05 or focused:
            strength = 0.42 * self.amp if item is self.hover else 0.2
            cy = y + item.size / 2
            glow = cairo.RadialGradient(item.x, cy, 0, item.x, cy, item.size * 0.95)
            glow.add_color_stop_rgba(0, *GOLD, strength)
            glow.add_color_stop_rgba(1, *GOLD, 0)
            c.set_source(glow)
            c.arc(item.x, cy, item.size * 0.95, 0, 2 * math.pi)
            c.fill()
        hidden = item.windows and all(w.is_minimized() for w in item.windows)
        if item.surface:
            c.save()
            c.translate(item.x - item.size / 2, y)
            c.scale(item.size / item.surface.get_width(), item.size / item.surface.get_height())
            c.set_source_surface(item.surface, 0, 0)
            c.get_source().set_filter(cairo.FILTER_GOOD)
            c.paint_with_alpha(item.presence * (0.45 if hidden else 1.0))
            c.restore()
        count = min(3, len(item.windows))
        c.set_source_rgba(*GOLD, item.presence * (0.5 if hidden else 1))
        if focused:
            self.round(c, item.x - 8, self.h - 6, 16, 3, 1.5)
            c.fill()
        else:
            for n in range(count):
                c.arc(item.x + (n - (count - 1) / 2) * 6, self.h - 4.5, 1.8, 0, 2 * math.pi)
                c.fill()

    def bubble(self, c, item):
        text = item.name + (f"  ·  {len(item.windows)}" if len(item.windows) > 1 else "")
        layout = self.pango(c, text, 11.5, "JetBrains Mono Bold")
        width, height = layout.get_pixel_size()
        x = min(max(item.x - width / 2, 14), self.w - width - 14)
        y = self.h - 10 - item.size - height - 16
        self.round(c, x - 10, y - 5, width + 20, height + 10, 7)
        c.set_source_rgba(*DARK, 0.96 * self.amp)
        c.fill_preserve()
        c.set_source_rgba(*GOLD, 0.8 * self.amp)
        c.set_line_width(1)
        c.stroke()
        c.move_to(x, y)
        c.set_source_rgba(*GOLD, self.amp)
        PangoCairo.show_layout(c, layout)

    @staticmethod
    def pango(c, text, size, font):
        layout = PangoCairo.create_layout(c)
        desc = Pango.FontDescription(font)
        desc.set_absolute_size(size * 1.33 * Pango.SCALE)
        layout.set_font_description(desc)
        layout.set_text(text, -1)
        return layout

    def text(self, c, text, x, y, size, color, alpha, font):
        layout = self.pango(c, text, size, font)
        width, height = layout.get_pixel_size()
        c.move_to(x - width / 2, y - height / 2)
        c.set_source_rgba(*color, max(0, alpha))
        PangoCairo.show_layout(c, layout)

    @staticmethod
    def round(c, x, y, w, h, r):
        """Cut corners like the bars."""
        c.new_path()
        for px, py in ((x + r, y), (x + w, y), (x + w, y + h - r), (x + w - r, y + h), (x, y + h), (x, y + r)):
            c.line_to(px, py)
        c.close_path()

    # ---------- mouse ----------
    def on_motion(self, _, event):
        if self.pointer is None:
            self.get_window().raise_()
        self.pointer = event.x
        self.layout()
        self.hover = self.at(event.x)
        self.animate()
        return True

    def on_leave(self, _, event):
        if event.mode == Gdk.CrossingMode.NORMAL and not self.menu:
            self.pointer = None
            self.animate()
        return True

    def on_press(self, _, event):
        if event.button == 3 and event.type == Gdk.EventType.BUTTON_PRESS:
            item = self.at(event.x)
            if item:
                self.open_menu(item, event)
        return True

    def on_release(self, _, event):
        item = self.at(event.x)
        if item and event.button == 1:
            self.activate_item(item)
        elif item and event.button == 2:
            self.start(item)
        return True

    def on_scroll(self, _, event):
        item = self.at(event.x)
        if item and item.windows and event.direction in (Gdk.ScrollDirection.UP,
                                                         Gdk.ScrollDirection.DOWN):
            self.cycle(item, -1 if event.direction == Gdk.ScrollDirection.UP else 1)
        return True

    # ---------- actions ----------
    @staticmethod
    def focus_window(win):
        bspc(win, "-g", "hidden=off", "-f")

    def cycle(self, item, step=1):
        active = self.wnck.get_active_window()
        ids = [w.get_xid() for w in item.windows]
        here = ids.index(active.get_xid()) if active and active.get_xid() in ids else None
        self.focus_window(item.windows[0 if here is None else (here + step) % len(ids)])

    def activate_item(self, item):
        if item.windows:
            self.cycle(item)
        else:
            self.start(item)

    def start(self, item, action=None):
        if not item.app:
            return
        item.bounce = time.monotonic()
        self.burst(item)
        self.animate()
        context = Gdk.Display.get_default().get_app_launch_context()
        try:
            if action:
                item.app.launch_action(action, context)
            else:
                item.app.launch([], context)
        except GLib.Error as error:
            run("notify-send", "Dock", f"{item.name} does not start: {error.message}")

    def toggle_pin(self, item):
        pinned = [k for k in self.cfg["pinned"] if k != item.key]
        if len(pinned) == len(self.cfg["pinned"]):
            pinned.append(item.key)
        self.cfg["pinned"] = pinned
        save_config(self.cfg)
        self.refresh()

    def open_menu(self, item, event):
        menu = Gtk.Menu()
        self.menu = menu

        def add(label, action=None, parent=menu):
            row = Gtk.MenuItem(label=label)
            row.set_sensitive(action is not None)
            if action:
                row.connect("activate", lambda *_: action())
            parent.append(row)
            return row

        def line():
            menu.append(Gtk.SeparatorMenuItem())

        add(item.name)
        line()
        for win in item.windows:
            space = win.get_workspace()
            where = str(space.get_number() + 1).translate(str.maketrans("0123456789", DIGITS)) \
                if space else "–"
            title = win.get_name() or item.name
            title = title if len(title) <= 46 else title[:45] + "…"
            add(f"{where}   {title}", lambda w=win: self.focus_window(w))
        if item.windows:
            line()
        if item.app:
            add("New window" if item.windows else "Open", lambda: self.start(item))
            for action in item.app.list_actions():
                add(item.app.get_action_name(action), lambda a=action: self.start(item, a))
            pinned = item.key in self.cfg["pinned"]
            add("Unpin" if pinned else "Keep in dock",
                lambda: self.toggle_pin(item))
        if item.windows:
            wins = list(item.windows)
            if any(not w.is_minimized() for w in wins):
                add("Hide", lambda: [bspc(w, "-g", "hidden=on") for w in wins])
            else:
                add("Show", lambda: [self.focus_window(w) for w in wins])
            move = Gtk.MenuItem(label="Move to workspace")
            sub = Gtk.Menu()
            for space in self.wnck.get_workspaces():
                number = space.get_number() + 1
                add(str(number).translate(str.maketrans("0123456789", DIGITS)),
                    lambda n=number: [bspc(w, "-d", f"^{n}") for w in wins], sub)
            move.set_submenu(sub)
            menu.append(move)
            line()
            add("Close" if len(wins) == 1 else f"All {len(wins)} windows: close",
                lambda: [bspc(w, "-c") for w in wins])

        def closed(*_):
            self.menu, self.pointer = None, None
            self.animate()

        menu.connect("deactivate", closed)
        menu.show_all()
        rect = Gdk.Rectangle()
        rect.x, rect.y = int(item.x), int(self.h - 14 - item.size)
        rect.width = rect.height = 1
        menu.popup_at_rect(self.get_window(), rect, Gdk.Gravity.NORTH, Gdk.Gravity.SOUTH, event)


def main():
    lock = open(Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "desert-matrix-dock.lock", "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("The dock is already running.")
    settings = Gtk.Settings.get_default()
    if settings is None:
        sys.exit("No display found.")
    settings.set_property("gtk-icon-theme-name", load_config()["icon_theme"])
    css = Gtk.CssProvider()
    css.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 700)
    dock = Dock()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, Gtk.main_quit)
    Gtk.main()
    del dock


if __name__ == "__main__":
    main()
