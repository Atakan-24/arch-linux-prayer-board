"""Full screen launcher and session menu. Usage: launcher.py [session]"""
import json
import math
import random
import subprocess
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path.home() / ".local/share/desert-matrix/dock")]
import cockpit as ck  # noqa: E402
from cockpit import GOLD, PALE, RED, SAND, Gdk, GLib, Gtk, cairo  # noqa: E402
from gi.repository import GdkPixbuf, Gio  # noqa: E402

USAGE = ck.HOME / ".local/state/desert-matrix/launcher.json"
FIRST = ["desert-matrix-quran", "google-chrome", "chromium", "firefox", 
         "dm-claude-code", "gold-terminal", "thunar"]
SESSION = [("lock", "LOCK", ["gtk-launch", "dm-prayer-lock"], False),
           ("sleep", "SUSPEND", ["systemctl", "suspend"], True),
           ("logout", "LOG OUT", ["bspc", "quit"], True),
           ("restart", "RESTART", ["systemctl", "reboot"], True),
           ("power", "SHUT DOWN", ["systemctl", "poweroff"], True)]


class Tile:
    def __init__(self, name, image, action, key="", confirm=False):
        self.name, self.image, self.action, self.key, self.confirm = name, image, action, key, confirm
        self.hover, self.born, self.armed = 0.0, 0.0, 0.0


def surface(pixbuf):
    return Gdk.cairo_surface_create_from_pixbuf(pixbuf, 1, None)


def apps():
    from dock import load_config
    cfg = load_config()
    Gtk.Settings.get_default().set_property("gtk-icon-theme-name", cfg["icon_theme"])
    theme = Gtk.IconTheme.get_default()
    try:
        used = json.loads(USAGE.read_text())
    except (OSError, ValueError):
        used = {}
    found, seen = [], set()
    for app in Gio.AppInfo.get_all():
        aid = app.get_id() or ""
        name = cfg["names"].get(aid) or app.get_display_name()
        if not app.should_show() or name in seen:
            continue
        seen.add(name)
        stem = aid.removesuffix(".desktop")
        rank = (-used.get(aid, 0), FIRST.index(stem) if stem in FIRST else 99, name.casefold())
        found.append((rank, name, aid, app))
    tiles = []
    for _, name, aid, app in sorted(found, key=lambda f: f[0]):
        tile = Tile(name, None, app, aid)

        def load(app=app, aid=aid):
            own = cfg["icons"].get(aid)
            try:
                if own and Path(own).exists():
                    return surface(GdkPixbuf.Pixbuf.new_from_file_at_size(own, 112, 112))
                info = app.get_icon() and theme.lookup_by_gicon(app.get_icon(), 112, Gtk.IconLookupFlags.FORCE_SIZE)
                return surface(info.load_icon() if info else theme.load_icon(
                    "application-x-executable", 112, Gtk.IconLookupFlags.FORCE_SIZE))
            except GLib.Error:
                return ck.icon("apps", 112)
        tile.load = load
        tiles.append(tile)
    return tiles


class Overlay(Gtk.Window):
    def __init__(self, session):
        super().__init__(type=Gtk.WindowType.POPUP, title="Desert Matrix Launcher")
        self.geo, self.session = ck.monitor(), session
        self.scale = min(self.geo.width / 1920, self.geo.height / 1080)
        ck.rgba_window(self)
        self.set_default_size(self.geo.width, self.geo.height)
        self.move(self.geo.x, self.geo.y)
        self.set_wmclass("desert-matrix-starter", "Desert-matrix-launcher")
        self.add_events(Gdk.EventMask.ALL_EVENTS_MASK)
        if session:
            self.all = [Tile(n, ck.icon(i, 88), cmd, confirm=q) for i, n, cmd, q in SESSION]
        else:
            self.all = apps()
        self.cols, self.rows = (5, 1) if session else (7, 4)
        self.query, self.page, self.pick = "", 0, -1 if session else 0
        self.pointer, self.closing, self.launched, self.message = None, 0.0, None, ""
        self.start = self.stamp = time.monotonic()
        self.connect("draw", self.on_draw)
        self.connect("key-press-event", self.on_key)
        self.connect("motion-notify-event", self.on_move)
        self.connect("button-press-event", self.on_click)
        self.connect("scroll-event", self.on_scroll)
        self.connect("map-event", lambda *_: GLib.timeout_add(30, self.grab))
        self.realize()
        self.rain = []
        for _ in range(34):
            image = cairo.ImageSurface.create_from_png(str(ck.ART / f"regen{random.randrange(10)}.png"))
            native = self.get_window().create_similar_surface(cairo.Content.COLOR_ALPHA, image.get_width(),
                                                              image.get_height())
            cr = cairo.Context(native)
            cr.set_source_surface(image)
            cr.paint()
            self.rain.append([native, random.random() * self.geo.width, random.uniform(-400, self.geo.height),
                              random.uniform(120, 330), random.uniform(.10, .32), image.get_height()])
        self.filter()
        self.show_all()
        self.add_tick_callback(self.tick)

    def grab(self):
        seat = Gdk.Display.get_default().get_default_seat()
        state = seat.grab(self.get_window(), Gdk.SeatCapabilities.ALL, True, None, None, None)
        self.tries = getattr(self, "tries", 0) + 1
        return state != Gdk.GrabStatus.SUCCESS and self.tries < 20

    # ---------- selection ----------
    def filter(self):
        words = self.query.casefold().split()
        self.found = [t for t in self.all if all(w in t.name.casefold() for w in words)]
        self.found.sort(key=lambda t: not t.name.casefold().startswith(self.query.casefold()) if self.query else 0)
        self.page = 0
        self.born()
        if not self.session:
            self.pick = 0 if self.found else -1

    def born(self):
        now = time.monotonic()
        for i, tile in enumerate(self.visible()):
            tile.born = now + (.012 if self.query else .022) * i

    def visible(self):
        size = self.cols * self.rows
        return self.found[self.page * size:(self.page + 1) * size]

    def spot(self, i):
        s = self.scale
        if self.session:
            w, h, top = 230 * s, 250 * s, 430 * s
        else:
            w, h, top = 196 * s, 178 * s, 265 * s
        left = (self.geo.width - w * self.cols) / 2
        return left + (i % self.cols) * w, top + (i // self.cols) * h, w, h

    def over(self, x, y):
        for i, _ in enumerate(self.visible()):
            tx, ty, w, h = self.spot(i)
            if tx + 6 <= x < tx + w - 6 and ty + 4 <= y < ty + h - 4:
                return i
        return -1

    # ---------- flow ----------
    def close_all(self):
        if not self.closing:
            self.closing = time.monotonic()

    def go(self, i):
        tiles = self.visible()
        if self.closing or not 0 <= i < len(tiles):
            return
        tile = tiles[i]
        if tile.confirm and time.monotonic() - tile.armed > 4:
            for other in tiles:
                other.armed = 0.0
            tile.armed = time.monotonic()
            return
        self.launched = tile
        try:
            if self.session:
                self.after = tile.action
            else:
                self.after = None
                tile.action.launch([], Gdk.Display.get_default().get_app_launch_context())
                self.count(tile.key)
        except GLib.Error as error:
            self.message, self.launched = error.message, None
            return
        self.close_all()

    @staticmethod
    def count(key):
        try:
            used = json.loads(USAGE.read_text())
        except (OSError, ValueError):
            used = {}
        used[key] = used.get(key, 0) + 1
        USAGE.parent.mkdir(parents=True, exist_ok=True)
        USAGE.write_text(json.dumps(used))

    def turn(self, step):
        pages = max(1, math.ceil(len(self.found) / (self.cols * self.rows)))
        new = max(0, min(pages - 1, self.page + step))
        if new != self.page:
            self.page = new
            self.pick = 0
            self.born()

    def on_move(self, _, event):
        i = self.over(event.x, event.y)
        if i >= 0 or self.session:
            self.pick = i

    def on_click(self, _, event):
        i = self.over(event.x, event.y)
        if event.type == Gdk.EventType.BUTTON_PRESS:
            self.go(i) if i >= 0 else self.close_all()
        return True

    def on_scroll(self, _, event):
        self.turn({Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(event.direction, 0))

    def on_key(self, _, event):
        name = Gdk.keyval_name(event.keyval) or ""
        moves = {"Left": -1, "Right": 1, "Up": -self.cols, "Down": self.cols, "Tab": 1}
        if name == "Escape":
            if self.query:
                self.query = ""
                self.filter()
            else:
                self.close_all()
        elif name in ("Return", "KP_Enter"):
            self.go(self.pick)
        elif name in moves:
            new = self.pick + moves[name]
            if 0 <= new < len(self.visible()):
                self.pick = new
            elif new > 0:
                self.turn(1)
            else:
                self.turn(-1)
        elif self.session:
            return True
        elif name == "BackSpace":
            self.query = self.query[:-1]
            self.filter()
        else:
            char = chr(Gdk.keyval_to_unicode(event.keyval) or 0)
            if char.isprintable() and char != "\0" and not event.state & Gdk.ModifierType.CONTROL_MASK:
                self.query += char
                self.filter()
        return True

    def tick(self, *_):
        now = time.monotonic()
        dt, self.stamp = min(.05, now - self.stamp), now
        for d in self.rain:
            d[2] += d[3] * dt
            if d[2] > self.geo.height:
                d[2] = -d[5]
        for i, tile in enumerate(self.visible()):
            tile.hover += ((1.0 if i == self.pick else 0.0) - tile.hover) * min(1, dt * 14)
        if self.closing and now - self.closing > .26:
            self.hide()
            if self.launched and self.after:
                subprocess.Popen(self.after)
            Gtk.main_quit()
            return False
        self.queue_draw()
        return True

    # ---------- drawing ----------
    def on_draw(self, _, c):
        now, s, w, h = time.monotonic(), self.scale, self.geo.width, self.geo.height
        gone = ck.clamp((now - self.closing) / .24) if self.closing else 0
        fade = ck.clamp((now - self.start) / .22) * (1 - gone)
        ck.clear(c)
        c.push_group()
        c.set_source_rgba(.022, .015, .008, .93)
        c.paint()
        for image, x, y, _, alpha, _ in self.rain:
            c.set_source_surface(image, round(x), round(y))
            c.paint_with_alpha(alpha)
        if self.session:
            ck.text(c, ck.scramble("SESSION", (now - self.start) / .5), w / 2, 300 * s, 44 * s, GOLD, 1, .5, spacing=16)
            ck.text(c, "ESC TO CLOSE", w / 2, 360 * s, 14 * s, SAND, 1, .5, spacing=4)
        else:
            bw = 760 * s * ck.ease((now - self.start) / .35)
            ck.panel(c, (w - bw) / 2, 130 * s, bw, 68 * s, 16, .35)
            if bw > 700 * s:
                blink = "_" if int(now * 2) % 2 else " "
                left = (w - bw) / 2 + 28 * s
                ck.text(c, ">", left, 164 * s, 25 * s, SAND)
                shown = self.query + blink if self.query else ck.scramble("Search apps", (now - self.start) / .6)
                ck.text(c, shown, left + 32 * s, 164 * s, 24 * s, PALE if self.query else SAND, weight="Bold")
                ck.text(c, f"{len(self.found)} APPS", (w + bw) / 2 - 28 * s, 164 * s, 12 * s, SAND, 1, 1, spacing=2)
        for i, tile in enumerate(self.visible()):
            self.tile(c, i, tile, now, gone)
        if not self.found:
            ck.text(c, "Nothing found", w / 2, 460 * s, 22 * s, SAND, 1, .5)
        if self.message:
            ck.text(c, self.message, w / 2, 1000 * s, 15 * s, RED, 1, .5)
        pages = math.ceil(len(self.found) / (self.cols * self.rows))
        for p in range(pages if pages > 1 else 0):
            c.set_source_rgba(*GOLD, 1 if p == self.page else .3)
            c.rectangle(w / 2 + (p - (pages - 1) / 2) * 34 * s - 12 * s, 1010 * s, 24 * s, 3)
            c.fill()
        c.pop_group_to_source()
        c.paint_with_alpha(fade)
        return True

    def tile(self, c, i, tile, now, gone):
        s = self.scale
        p = (now - tile.born) / .42
        if p <= 0:
            return
        if tile.image is None:
            tile.image = tile.load()
        x, y, w, h = self.spot(i)
        cx, cy = x + w / 2, y + h * .42
        grow = ck.back(p) * (1 + .13 * tile.hover)
        if gone:
            grow *= 1 + 1.4 * gone if tile is self.launched else 1 - .35 * gone
        cy += (1 - ck.ease(p)) * 150 * s
        alpha = ck.clamp(p * 1.6)
        armed = now - tile.armed < 4
        if tile.hover > .02 or armed or self.session:
            ck.panel(c, x + 8, y + 4 + (1 - ck.ease(p)) * 150 * s, w - 16, h - 8, 16,
                     1.0 if armed else tile.hover, (.055, .039, .024, .75 * alpha), RED if armed else None)
        size = (100 if self.session else 84) * s * grow
        if tile.hover > .02:
            glow = cairo.RadialGradient(cx, cy, 0, cx, cy, size)
            glow.add_color_stop_rgba(0, *GOLD, .32 * tile.hover)
            glow.add_color_stop_rgba(1, *GOLD, 0)
            c.set_source(glow)
            c.arc(cx, cy, size, 0, 7)
            c.fill()
        c.save()
        c.translate(cx - size / 2, cy - size / 2)
        c.scale(size / tile.image.get_width(), size / tile.image.get_height())
        c.set_source_surface(tile.image)
        c.paint_with_alpha(alpha)
        c.restore()
        name = "CLICK AGAIN" if armed else ck.scramble(tile.name, p) if p < 1 else tile.name
        ck.text(c, name, cx, y + h * .84 + (1 - ck.ease(p)) * 150 * s, (13 if not armed else 12) * s,
                RED if armed else PALE if tile.hover > .5 else GOLD, alpha, .5, width=w - 24, center=True)


if __name__ == "__main__":
    session = sys.argv[1:] == ["session"]
    guard = ck.toggle("starter")
    overlay = Overlay(session)
    ck.on_term(overlay.close_all)
    Gtk.main()
