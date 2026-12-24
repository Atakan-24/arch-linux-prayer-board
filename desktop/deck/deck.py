"""Desert Matrix deck: top bar, bottom bar and the app dock.

Started by the desert-matrix command.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path.home() / ".local/share/desert-matrix/dock"),
                str(Path.home() / ".local/share/desert-matrix/prayer")]
import cockpit as ck  # noqa: E402
from cockpit import GOLD, PALE, RED, SAND, Gdk, GLib, Gtk, cairo  # noqa: E402
import dock as dockmodule  # noqa: E402
import devices  # noqa: E402
from dock import Gio  # noqa: E402

dockmodule.GOLD, dockmodule.SAND = ck.GOLD, ck.SAND
if ck.THEME != "gold":
    dockmodule.DARK = tuple(v * .08 for v in ck.GOLD)

HEIGHT, KEY = 46, 38
PRAYERS = {"Imsak": "إمساك", "Fajr": "الفجر", "Sunrise": "الشروق", "Dhuhr": "الظهر", "Asr": "العصر",
           "Maghrib": "المغرب", "Isha": "العشاء"}
SHORT = {"Sunrise": "SHURUQ"}
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class Key:
    """A key: icon, label on hover, actions."""

    def __init__(self, icon=None, label="", left=None, right=None, scroll=None, width=44):
        self.icon, self.label, self.left, self.right, self.scroll = icon, label, left, right, scroll
        self.base = self.width = width
        self.hover, self.press, self.x = 0.0, 0.0, 0.0
        self.on = False
        self.extra = None

    def full(self, c):
        if self.extra is None:
            self.extra = ck.layout(c, self.label, 12, spacing=1.5).get_pixel_size()[0] + 14 if self.label else 0
        return self.extra

    def draw(self, c, y, h):
        w, glow = self.width, max(self.hover, .55 if self.on else 0)
        ck.panel(c, self.x, y, w, h, 9, glow)
        color = PALE if self.hover > .5 else GOLD
        if self.icon:
            image = ck.icon(self.icon, 20, color)
            c.set_source_surface(image, round(self.x + (self.base - 20) / 2), round(y + (h - 20) / 2 + self.press))
            c.paint()
        if self.hover > .04 and self.label:
            c.save()
            c.rectangle(self.x + self.base - 4, y, w - self.base, h)
            c.clip()
            ck.text(c, ck.scramble(self.label, self.hover), self.x + self.base - 4, y + h / 2, 12,
                    PALE, self.hover, spacing=1.5)
            c.restore()
        if glow > .04:
            c.set_source_rgba(*GOLD, glow)
            c.rectangle(self.x + 8, y + h - 3, (w - 22) * glow, 2)
            c.fill()


class Space(Key):
    def __init__(self, number, active, used, **kw):
        super().__init__(width=40, **kw)
        self.number, self.on, self.used = number, active, used

    def draw(self, c, y, h):
        if self.on:
            ck.cut(c, self.x + .5, y + .5, self.width - 1, h - 1, 9)
            c.set_source_rgb(*GOLD)
            c.fill()
        else:
            ck.panel(c, self.x, y, self.width, h, 9, self.hover)
        color = (.11, .07, .03) if self.on else PALE if self.hover > .5 else GOLD
        ck.text(c, str(self.number).translate(ck.DIGITS), self.x + self.width / 2, y + h / 2 - 1, 23, color,
                1 if self.on or self.used or self.hover > .3 else .5, .5, font=ck.ARAB)
        if self.used and not self.on:
            c.set_source_rgb(*GOLD)
            c.rectangle(self.x + self.width / 2 - 5, y + h - 4, 10, 2)
            c.fill()


class Stat(Key):
    """A reading with a small history graph."""

    def __init__(self, name, width, **kw):
        super().__init__(width=width, **kw)
        self.name, self.value, self.level = name, "", [0.0] * 34

    def push(self, value, level):
        self.value = value
        self.level = self.level[1:] + [ck.clamp(level)]

    def draw(self, c, y, h):
        ck.panel(c, self.x, y, self.width, h, 9, self.hover)
        c.save()
        ck.cut(c, self.x + 1, y + 1, self.width - 2, h - 2, 9)
        c.clip()
        step = self.width / (len(self.level) - 1)
        points = [(self.x + i * step, y + h - 3 - v * (h - 8)) for i, v in enumerate(self.level)]
        c.move_to(self.x, y + h)
        for p in points:
            c.line_to(*p)
        c.line_to(self.x + self.width, y + h)
        c.close_path()
        shade = cairo.LinearGradient(0, y, 0, y + h)
        shade.add_color_stop_rgba(0, *GOLD, .34)
        shade.add_color_stop_rgba(1, *GOLD, .03)
        c.set_source(shade)
        c.fill()
        for i, p in enumerate(points):
            (c.line_to if i else c.move_to)(*p)
        c.set_source_rgba(*GOLD, .55)
        c.set_line_width(1)
        c.stroke()
        c.restore()
        ck.text(c, self.name, self.x + 11, y + 11, 9, SAND, spacing=1.5)
        ck.text(c, self.value, self.x + 11, y + 25, 14, RED if self.level[-1] > .93 else PALE)


class Prayer(Key):
    def __init__(self, name, at, following, **kw):
        super().__init__(width=74, **kw)
        self.name, self.at, self.on = name, at, following

    def draw(self, c, y, h):
        if self.on:
            ck.cut(c, self.x + .5, y + .5, self.width - 1, h - 1, 9)
            c.set_source_rgb(*GOLD)
            c.fill()
        elif self.hover > .02:
            ck.panel(c, self.x, y, self.width, h, 9, self.hover)
        dark = (.11, .07, .03)
        title = SHORT.get(self.name, self.name.upper())
        if self.hover > .5:
            ck.text(c, PRAYERS.get(self.name, title), self.x + self.width / 2, y + 10, 15,
                    dark if self.on else PALE, 1, .5, font=ck.ARAB)
        else:
            ck.text(c, title, self.x + self.width / 2, y + 11, 9, dark if self.on else SAND, 1, .5, spacing=1)
        ck.text(c, self.at, self.x + self.width / 2, y + 26, 14, dark if self.on else GOLD, 1, .5)


class Words(Key):
    """Two-line display such as clock or countdown."""

    def __init__(self, width, **kw):
        super().__init__(width=width, **kw)
        self.top, self.bottom, self.color = "", "", PALE

    def draw(self, c, y, h):
        ck.panel(c, self.x, y, self.width, h, 9, self.hover)
        ck.text(c, self.top, self.x + self.width / 2, y + 11, 9, SAND, 1, .5, spacing=1)
        ck.text(c, self.bottom, self.x + self.width / 2, y + 26, 15, self.color, 1, .5)


class Bar(Gtk.Window):
    def __init__(self, geo, top):
        super().__init__(type=Gtk.WindowType.POPUP, title="Desert Matrix bar " + ("top" if top else "bottom"))
        self.geo, self.top = geo, top
        self.zones = {"left": [], "center": [], "right": []}
        self.pointer, self.ticking, self.stamp, self.held = None, 0, 0.0, None
        self.sweep = time.monotonic()
        self.set_wmclass("desert-matrix-deck", "Desert-matrix-deck")
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_accept_focus(False)
        ck.rgba_window(self)
        self.set_size_request(geo.width, HEIGHT)
        self.move(geo.x, geo.y if top else geo.y + geo.height - HEIGHT)
        self.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK
                        | Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.BUTTON_PRESS_MASK
                        | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.SCROLL_MASK)
        self.connect("draw", self.on_draw)
        for name in ("motion-notify-event", "enter-notify-event"):
            self.connect(name, self.on_move)
        self.connect("leave-notify-event", self.on_leave)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", self.on_release)
        self.connect("scroll-event", self.on_scroll)
        self.show_all()

    def keys(self):
        return [k for zone in self.zones.values() for k in zone]

    def place(self):
        gap = 5
        x = 8
        for k in self.zones["left"]:
            k.x, x = x, x + k.width + gap
        left = x
        right = x = self.geo.width - 8 - sum(k.width + gap for k in self.zones["right"]) + gap
        for k in self.zones["right"]:
            k.x, x = x, x + k.width + gap
        # On small screens the times farthest from the next prayer are dropped first.
        shown = list(self.zones["center"])
        hit = next((i for i, k in enumerate(shown) if k.on), 0)
        order = sorted(shown[:-1], key=lambda k: -abs(shown.index(k) - hit))
        while order and sum(k.width + gap for k in shown) > right - left - 2 * gap:
            gone = order.pop(0)
            gone.x = -9999
            shown.remove(gone)
        total = sum(k.width + gap for k in shown) - gap
        x = max(left + gap, min((self.geo.width - total) / 2, right - total - 2 * gap))
        for k in shown:
            k.x, x = x, x + k.width + gap

    def at(self, x):
        return next((k for k in self.keys() if k.x <= x < k.x + k.width), None)

    def animate(self):
        if not self.ticking:
            self.stamp = time.monotonic()
            self.ticking = self.add_tick_callback(self.tick)

    def tick(self, *_):
        now = time.monotonic()
        dt, self.stamp = min(.05, now - self.stamp), now
        over = self.at(self.pointer) if self.pointer is not None else None
        busy = now - self.sweep < 1.5
        for k in self.keys():
            goal = 1.0 if k is over else 0.0
            if abs(k.hover - goal) > .01:
                k.hover += (goal - k.hover) * min(1, dt * 13)
                busy = True
            else:
                k.hover = goal
            k.press = 2 if k is self.held else 0
            if k.extra:
                k.width = k.base + k.extra * ck.ease(k.hover)
        self.queue_draw()
        if not busy:
            self.ticking = 0
        return busy

    def on_draw(self, _, c):
        ck.clear(c)
        shade = cairo.LinearGradient(0, 0, 0, HEIGHT)
        a, b = (.95, .80) if self.top else (.80, .95)
        shade.add_color_stop_rgba(0, *(v * .032 for v in GOLD), a)
        shade.add_color_stop_rgba(1, *(v * .032 for v in GOLD), b)
        c.set_source(shade)
        c.paint()
        line = cairo.LinearGradient(0, 0, self.geo.width, 0)
        for p, alpha in ((0, .15), (.5, .85), (1, .15)):
            line.add_color_stop_rgba(p, *GOLD, alpha)
        c.set_source(line)
        c.rectangle(0, HEIGHT - 1 if self.top else 0, self.geo.width, 1)
        c.fill()
        age = (time.monotonic() - self.sweep) / 1.5
        if 0 <= age <= 1:
            x = (age if self.top else 1 - age) * (self.geo.width + 500) - 250
            light = cairo.LinearGradient(x - 250, 0, x + 250, 0)
            for p, alpha in ((0, 0), (.5, .22), (1, 0)):
                light.add_color_stop_rgba(p, *GOLD, alpha)
            c.set_source(light)
            c.rectangle(x - 250, 0, 500, HEIGHT)
            c.fill()
            c.set_source_rgba(*PALE, .9 * (1 - abs(2 * age - 1)))
            c.rectangle(x - 70, HEIGHT - 1 if self.top else 0, 140, 1)
            c.fill()
        for k in self.keys():
            k.full(c)
        self.place()
        for k in self.keys():
            k.draw(c, (HEIGHT - KEY) // 2, KEY)
        return True

    def on_move(self, _, event):
        self.pointer = event.x
        self.animate()

    def on_leave(self, _, event):
        self.pointer = None
        self.animate()

    def on_press(self, _, event):
        if event.type == Gdk.EventType.BUTTON_PRESS:
            self.held = self.at(event.x)
            self.animate()
        return True

    def on_release(self, _, event):
        key, held, self.held = self.at(event.x), self.held, None
        self.animate()
        if key and key is held:
            action = {1: key.left, 3: key.right or key.left}.get(event.button)
            if action:
                action()
        return True

    def on_scroll(self, _, event):
        key = self.at(event.x)
        step = {Gdk.ScrollDirection.UP: 1, Gdk.ScrollDirection.DOWN: -1}.get(event.direction)
        if key and key.scroll and step:
            key.scroll(step)
        return True


def tool(name, *args):
    return lambda: ck.python(Path(__file__).with_name(name), *args)


def scene(*args):
    return lambda: ck.python(ck.SCENE, *args)


def board():
    return scene("show", "orbit")


class Deck:
    def __init__(self):
        geo = ck.monitor()
        self.top, self.bottom = Bar(geo, True), Bar(geo, False)
        self.dock = dockmodule.Dock()
        self.dock.connect("hide", lambda *_: (self.top.hide(), self.bottom.hide()))
        self.dock.connect("show", lambda *_: (self.top.show(), self.bottom.show(), self.lift()))
        self.wnck = self.dock.wnck
        self.top.zones["left"] = [
            Key("power", "SESSION", tool("launcher.py", "session")),
            Key("apps", "APPS", tool("launcher.py")),
            Key("lock", "LOCK", tool("lock.py")),
            Key("moon", "PRAYER", board(), scene("now")),
        ]
        self.rain = Key("rain", "BACKGROUND", scene("toggle"), scene("settings"))
        self.bottom.zones["left"] = [
            self.rain,
            Key("sun", "LIGHT", tool("control.py")),
            Key("sound", "SOUND", tool("control.py"), lambda: ck.run("pavucontrol"), self.volume),
            Key("wifi", "WIFI", tool("wifi.py"), lambda: ck.run("nm-connection-editor")),
            Key("bluetooth", "BLUETOOTH", lambda: ck.run("blueman-manager")),
            Key("photo", "SCREENSHOT", tool("screenshot.py")),
            Key("settings", "CONTROL", tool("control.py")),
        ]
        self.azan = Key("bell", "AZAN", self.toggle_azan, lambda: ck.python(ck.AZAN, "settings"))
        self.clock = Words(112, left=board())
        self.left_time = Words(124, left=board(), right=scene("now"))
        self.stats = {n: Stat(n, w, left=self.monitor) for n, w in
                      (("CPU", 92), ("RAM", 92), ("NET", 104), ("DISK", 92))}
        self.bottom.zones["right"] = list(self.stats.values())
        for name in ("active-workspace-changed", "workspace-created", "workspace-destroyed",
                     "window-opened", "window-closed"):
            self.wnck.connect(name, lambda *_: GLib.idle_add(self.spaces))
        self.times = None
        self.cpu, self.net, self.when = self.read_cpu(), self.read_net(), time.monotonic()
        self.lift()
        self.watch = Gio.File.new_for_path(str(ck.CONFIG / "scene.json")).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES)
        self.watch.connect("changed", lambda *_: GLib.timeout_add(80, self.theme))
        # Keep the dock between the keys on the left and the readings on the right.
        side = max(sum(k.width + 5 for k in self.bottom.zones[z]) for z in ("left", "right")) + 24
        self.dock.cfg["max_width"] = max(160, min(self.dock.cfg["max_width"], self.bottom.geo.width - 2 * side))
        self.padding()
        GLib.timeout_add(2500, self.padding)
        self.spaces()
        self.second()
        self.measure()
        GLib.timeout_add(1000, self.second)
        GLib.timeout_add(14000, self.shine)
        GLib.timeout_add(2000, self.measure)

    def lift(self):
        """Keep the dock above the bottom bar, or the icons are hidden and dead."""
        def raise_dock():
            if self.dock.get_visible() and self.dock.get_window():
                self.dock.get_window().raise_()
            return False
        raise_dock()
        for delay in (150, 600):
            GLib.timeout_add(delay, raise_dock)

    @staticmethod
    def theme():
        """New color theme: the bars reload in place, hidden by the transition."""
        if ck.themes.current() != ck.THEME:
            os.execv(sys.executable, [sys.executable, "-B", str(Path(__file__).resolve())])
        return False

    def shine(self):
        """Now and then a streak of light runs through both bars."""
        for bar in (self.top, self.bottom):
            if bar.get_visible():
                bar.sweep = time.monotonic()
                bar.animate()
        return True

    @staticmethod
    def padding():
        """Reserve room for the bars."""
        try:
            for mon in subprocess.check_output(["bspc", "query", "-M"], text=True, timeout=2).split():
                for side in ("top_padding", "bottom_padding"):
                    subprocess.run(["bspc", "config", "-m", mon, side, str(HEIGHT)], timeout=2)
        except (OSError, subprocess.SubprocessError) as error:
            print("bspc:", error, file=sys.stderr)
        return False

    @staticmethod
    def monitor():
        devices.terminal("System", "btop" if shutil.which("btop") else "top")

    # ---------- workspaces ----------
    def spaces(self):
        active = self.wnck.get_active_workspace()
        used = {w.get_workspace().get_number() for w in self.wnck.get_windows()
                if w.get_workspace() and not w.is_skip_tasklist()}
        old = {k.number: k for k in self.top.zones["right"] if isinstance(k, Space)}
        keys = []
        for space in self.wnck.get_workspaces():
            n = space.get_number()
            key = Space(n + 1, active is not None and n == active.get_number(), n in used,
                        left=lambda n=n: ck.run("bspc", "desktop", "-f", f"^{n + 1}"),
                        scroll=lambda s: ck.run("bspc", "desktop", "-f", "prev.local" if s > 0 else "next.local"))
            if n + 1 in old:
                key.hover = old[n + 1].hover
            keys.append(key)
        count = Path(__file__).with_name("workspaces.py")
        self.top.zones["right"] = [
            Key("minus", "", lambda: ck.python(count, "remove"), width=30), *keys,
            Key("plus", "", lambda: ck.python(count, "add"), width=30), self.azan, self.clock]
        self.top.queue_draw()
        return False

    # ---------- clock and prayer ----------
    def second(self):
        now = datetime.now()
        self.clock.top = f"{DAYS[now.weekday()].upper()} {now:%d.%m.%Y}"
        self.clock.bottom = f"{now:%H:%M:%S}"
        try:
            import data
            snap = data.snapshot()
            rows, following, rest = snap["rows"], snap["next_label"], snap["remaining"]
        except Exception as error:  # The bar has to work without a timetable.
            rows, following, rest = [], "", None
            if self.times is None:
                print("Prayer times:", error, file=sys.stderr)
        state = (tuple(map(tuple, rows)), following)
        if state != self.times:
            self.times = state
            self.top.zones["center"] = [
                Prayer(n, t, n == following, left=board(), right=scene("now"))
                for n, t in rows] + [self.left_time]
        if rest is not None:
            self.left_time.top = "UNTIL " + SHORT.get(following, following.upper())
            self.left_time.bottom = f"{rest // 3600:02}:{rest % 3600 // 60:02}:{rest % 60:02}"
            self.left_time.color = RED if rest <= 600 else PALE
        try:
            on = json.loads((ck.CONFIG / "azan.json").read_text()).get("enabled", True)
        except (OSError, ValueError):
            on = True
        self.azan.icon, self.azan.on, label = ("bell", True, "AZAN ON") if on else ("belloff", False, "AZAN OFF")
        if label != self.azan.label:
            self.azan.label, self.azan.extra = label, None
        try:
            self.rain.on = json.loads((ck.CONFIG / "scene.json").read_text()).get("background") != "board"
        except (OSError, ValueError):
            pass
        if self.top.get_visible():
            self.top.queue_draw()
        return True

    def toggle_azan(self):
        ck.python(ck.AZAN, "toggle")
        GLib.timeout_add(500, lambda: (self.second(), False)[1])

    def volume(self, step):
        ck.python(Path(__file__).with_name("control.py"), "volume", str(step * 5))

    # ---------- readings ----------
    @staticmethod
    def read_cpu():
        v = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
        return sum(v), v[3] + v[4]

    @staticmethod
    def read_net():
        total = 0
        for line in Path("/proc/net/dev").read_text().splitlines()[2:]:
            name, rest = line.split(":")
            if Path("/sys/class/net", name.strip(), "device").exists():
                v = rest.split()
                total += int(v[0]) + int(v[8])
        return total

    def measure(self):
        cpu, net, now = self.read_cpu(), self.read_net(), time.monotonic()
        load = 1 - (cpu[1] - self.cpu[1]) / max(1, cpu[0] - self.cpu[0])
        rate = max(0, net - self.net) / max(.001, now - self.when)
        self.cpu, self.net, self.when = cpu, net, now
        mem = {l.split(":")[0]: int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines()}
        used = mem["MemTotal"] - mem["MemAvailable"]
        disk = shutil.disk_usage("/")
        self.stats["CPU"].push(f"{100 * ck.clamp(load):.0f} %", load)
        self.stats["RAM"].push(f"{used / 1048576:.1f} G", used / mem["MemTotal"])
        self.stats["NET"].push(f"{rate / 1048576:.1f} MB/s" if rate > 1e6 else f"{rate / 1024:.0f} KB/s",
                                min(1, (rate / 12e6) ** .4))
        self.stats["DISK"].push(f"{disk.used / 2 ** 30:.0f} G", disk.used / disk.total)
        if self.bottom.get_visible():
            self.bottom.queue_draw()
        return True


def main():
    lock = open(ck.RUNTIME / "desert-matrix-deck.lock", "a")
    try:
        ck.fcntl.flock(lock, ck.fcntl.LOCK_EX | ck.fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("The deck is already running.")
    lock.truncate(0)
    lock.write(str(os.getpid()))
    lock.flush()
    settings = Gtk.Settings.get_default()
    if settings is None:
        sys.exit("No display found.")
    settings.set_property("gtk-icon-theme-name", dockmodule.load_config()["icon_theme"])
    css = Gtk.CssProvider()
    css.load_from_data(ck.themes.recolor(dockmodule.CSS, ck.THEME))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 700)
    deck = Deck()
    ck.on_term(Gtk.main_quit)
    Gtk.main()
    del deck


if __name__ == "__main__":
    os.environ.setdefault("GDK_BACKEND", "x11")
    main()
