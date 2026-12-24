"""Desert Matrix scene: animated background, idle screen, transitions.

scene.py                 run the service
scene.py matrix|code|salah|orbit   choose the background
scene.py toggle          next background
scene.py now             show the idle screen now
scene.py show code       show one scene full screen, any input closes it
scene.py transition arch play one transition
scene.py settings        window with all options
Settings: ~/.config/desert-matrix/scene.json
"""
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Wnck", "3.0")
import cairo  # noqa: E402
from gi.repository import Gdk, Gio, GLib, Gtk, Wnck  # noqa: E402

HOME = Path.home()
CONFIG = HOME / ".config/desert-matrix/scene.json"
KAIRO = HOME / ".local/share/desert-matrix/prayer"
SOUND = Path(os.environ.get("DM_SOUND", "/proc/asound"))
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
DEFAULTS = {"background": "matrix", "idle_minutes": 5, "transitions": True, "speed": 100, "fps": 24,
            "idle_view": "orbit", "color": "gold",
            "transition": "arch", "transition_speed": 100}
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
sys.path[:0] = [str(Path(__file__).parent), str(KAIRO)]
import transitions  # noqa: E402
from scenes import LABELS, PALETTES, SCENES, Sprites, addons, ck  # noqa: E402

for _file, _problem in addons().items():
    print(f"Scene {_file} skipped: {_problem}", file=sys.stderr)
VIEWS = dict(LABELS)
COLORS = {name: label for name, (label, _) in ck.themes.themes().items()}


def load():
    cfg = dict(DEFAULTS)
    try:
        cfg.update({k: v for k, v in json.loads(CONFIG.read_text()).items() if k in DEFAULTS})
    except (OSError, ValueError, AttributeError):
        pass
    return cfg


def save(**changes):
    cfg = {**load(), **changes}
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=1))
    os.replace(tmp, CONFIG)


class Stage(Gtk.Window):
    """Shows a scene: below all windows as background, or above them full screen."""

    def __init__(self, geo, above=False):
        super().__init__(type=Gtk.WindowType.POPUP if above else Gtk.WindowType.TOPLEVEL,
                         title="Desert Matrix " + ("Fullscreen" if above else "Background"))
        self.geo, self.above, self.painter, self.key = geo, above, None, None
        self.speed, self.fps, self.timer, self.paused = 1.0, 24, 0, False
        self.set_wmclass("desert-matrix-scene", "Desert-matrix-scene")
        self.set_type_hint(Gdk.WindowTypeHint.SPLASHSCREEN if above else Gdk.WindowTypeHint.DESKTOP)
        self.set_decorated(False)
        self.set_accept_focus(False)
        self.set_focus_on_map(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_app_paintable(True)
        self.stick()
        self.set_default_size(geo.width, geo.height)
        self.move(geo.x, geo.y)
        self.connect("draw", self.on_draw)
        self.realize()
        if above:
            blank = Gdk.Cursor.new_for_display(self.get_display(), Gdk.CursorType.BLANK_CURSOR)
            self.get_window().set_cursor(blank)

    def choose(self, name, color):
        """Switch scenes. The old one is freed, so only one is in memory."""
        if self.key != (name, color):
            self.painter = None
            self.key = (name, color)
            try:
                self.painter = SCENES[name](self.get_window(), self.geo.width, self.geo.height, color)
                self.painter.reset()
            except Exception as error:
                self.rescue(error)

    def rescue(self, error):
        """A broken scene must not take the desktop down: fall back to the rain."""
        import traceback
        traceback.print_exception(error)
        name, color = self.key
        if name != "matrix":
            print(f"Scene {name} stopped, showing the rain.", file=sys.stderr)
            self.painter = SCENES["matrix"](self.get_window(), self.geo.width, self.geo.height, color)
            self.painter.reset()

    def under(self):
        """Stack right above the bspwm root window, below bars and apps."""
        try:
            from board_platform import restack_bspwm
            restack_bspwm(self)
        except ImportError:
            self.get_window().lower()
        return False

    def open(self):
        if not self.get_visible():
            self.painter.reset()
            if self.above:
                self.show()
                self.get_window().raise_()
            else:
                self.under()
                self.show()
                GLib.timeout_add(400, self.under)
        self.run()

    def close_scene(self):
        self.stop()
        self.hide()

    def run(self):
        if not self.timer and not self.paused and self.get_visible():
            self.last = time.monotonic()
            self.timer = GLib.timeout_add(round(1000 / min(self.fps, self.painter.FPS)), self.frame)

    def stop(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0

    def pause(self, state):
        if state != self.paused:
            self.paused = state
            self.stop() if state else self.run()

    def frame(self):
        now = time.monotonic()
        dt, self.last = min(.1, now - self.last), now
        try:
            self.painter.step(dt * self.speed)
        except Exception as error:
            self.rescue(error)
        self.queue_draw()
        return True

    def on_draw(self, _, c):
        if self.painter:
            try:
                self.painter.draw(c)
            except Exception as error:
                self.rescue(error)
        return True

    # Same interface as an external board process
    def poll(self):
        return None if self.get_visible() else 0

    def terminate(self):
        self.close_scene()
        self.painter, self.key = None, None

    kill = terminate


class Transition(Gtk.Window):
    """Short transition above everything. Takes no clicks."""

    def __init__(self, geo):
        super().__init__(type=Gtk.WindowType.POPUP, title="Desert Matrix Transition")
        self.geo, self.scale = geo, min(geo.width / 1920, geo.height / 1080)
        self.set_wmclass("desert-matrix-transition", "Desert-matrix-transition")
        self.set_type_hint(Gdk.WindowTypeHint.NOTIFICATION)
        self.set_accept_focus(False)
        self.set_app_paintable(True)
        visual = self.get_screen().get_rgba_visual()
        if visual:
            self.set_visual(visual)
        self.set_default_size(geo.width, geo.height)
        self.move(geo.x, geo.y)
        self.connect("draw", self.on_draw)
        self.realize()
        self.input_shape_combine_region(cairo.Region())
        self.art, self.ticker, self.style = None, 0, None
        self.kind, self.color, self.speed = "arch", "gold", 1.0

    def play(self, text, direction=1):
        if not self.get_screen().is_composited():
            return
        if self.art is None or self.art.palette != self.color:
            self.art = Sprites(self.get_window(), self.scale, self.color)
        self.style = transitions.make(self.kind, self.art, self.geo.width, self.geo.height, text, direction)
        self.start = time.monotonic()
        self.show()
        self.get_window().raise_()
        if not self.ticker:
            self.ticker = self.add_tick_callback(self.tick)

    def tick(self, *_):
        if (time.monotonic() - self.start) * self.speed >= self.style.LENGTH:
            self.ticker = 0
            self.hide()
            return False
        self.queue_draw()
        return True

    def on_draw(self, _, c):
        c.set_operator(cairo.OPERATOR_SOURCE)
        c.set_source_rgba(0, 0, 0, 0)
        c.paint()
        c.set_operator(cairo.OPERATOR_OVER)
        p = min(1.0, (time.monotonic() - self.start) * self.speed / self.style.LENGTH)
        self.style.draw(c, p)
        return True


class Scene:
    def __init__(self):
        display = Gdk.Display.get_default()
        self.geo = (display.get_primary_monitor() or display.get_monitor(0)).get_geometry()
        self.cfg = load()
        self.matrix, self.full = Stage(self.geo), Stage(self.geo, True)
        self.fx = Transition(self.geo)
        self.board, self.blocked, self.forced = None, False, 0.0
        self.heard = time.monotonic()
        try:
            from display_idle import Idle
            self.idle = Idle()
        except (ImportError, OSError, RuntimeError) as error:
            print("Cannot measure idle time:", error, file=sys.stderr)
            self.idle = None
        Wnck.set_client_type(Wnck.ClientType.PAGER)
        self.wnck = Wnck.Screen.get_default()
        self.wnck.force_update()
        space = self.wnck.get_active_workspace()
        self.number = space.get_number() if space else 0
        self.wnck.connect("active-workspace-changed", self.on_workspace)
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        self.monitor = Gio.File.new_for_path(str(CONFIG)).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES)
        self.monitor.connect("changed", lambda *_: self.schedule())
        self.pending = 0
        self.apply(first=True)
        GLib.timeout_add(1000, self.watch)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self.show_now)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self.quit)

    # ---------- settings ----------
    def schedule(self):
        if not self.pending:
            self.pending = GLib.timeout_add(120, self.apply)

    def apply(self, first=False):
        self.pending = 0
        old, self.cfg = self.cfg, load()
        self.matrix.speed = max(20, min(300, self.cfg["speed"])) / 100
        self.matrix.fps = max(8, min(60, self.cfg["fps"]))
        self.fx.kind, self.fx.speed = self.cfg["transition"], max(40, min(250, self.cfg["transition_speed"])) / 100
        view = self.cfg["background"] if self.cfg["background"] in VIEWS else "matrix"
        color = self.cfg["color"] if self.cfg["color"] in PALETTES else "gold"
        changed = (old["background"], old["color"]) != (self.cfg["background"], self.cfg["color"])
        self.fx.color = color
        if changed and not first:
            self.transition("۞")
        elif not first and (old["transition"], old["transition_speed"]) != (self.cfg["transition"], self.cfg["transition_speed"]):
            self.transition(str(self.number + 1).translate(DIGITS))
        if view in SCENES:
            self.matrix.choose(view, color)
            self.matrix.stop()
            self.matrix.open()
        return False

    # ---------- transitions ----------
    def transition(self, text, direction=1):
        if self.cfg["transitions"]:
            self.fx.play(text, direction)

    def on_workspace(self, *_):
        space = self.wnck.get_active_workspace()
        if not space or space.get_number() == self.number:
            return
        old, self.number = self.number, space.get_number()
        if not self.fullscreen():
            self.transition(str(self.number + 1).translate(DIGITS), 1 if self.number > old else -1)

    # ---------- windows ----------
    def windows(self):
        space = self.wnck.get_active_workspace()
        for win in self.wnck.get_windows():
            if win.get_window_type() in (Wnck.WindowType.DOCK, Wnck.WindowType.DESKTOP) \
                    or win.is_minimized() or not (space and win.is_visible_on_workspace(space)):
                continue
            yield win

    def fullscreen(self):
        return any(w.is_fullscreen() for w in self.windows())

    def covered(self):
        screen = cairo.RectangleInt(self.geo.x, self.geo.y + 46, self.geo.width, self.geo.height - 92)
        free = cairo.Region(screen)
        for win in self.windows():
            free.subtract(cairo.RectangleInt(*win.get_geometry()))
        area = sum(r.width * r.height for r in map(free.get_rectangle, range(free.num_rectangles())))
        return area < .08 * screen.width * screen.height

    @staticmethod
    def sound():
        """Asks the sound card directly, works without PulseAudio."""
        for status in SOUND.glob("card*/pcm*p/sub*/status"):
            try:
                if "RUNNING" in status.read_text():
                    return True
            except OSError:
                continue
        return False

    # ---------- idle ----------
    def watch(self):
        idle = self.idle.ms() if self.idle else 0
        # Sound counts as use: idle time starts when it has been quiet that long.
        if self.sound():
            self.heard = time.monotonic()
        rest = min(idle, (time.monotonic() - self.heard) * 1000)
        if self.board:
            if self.board.poll() is not None:
                self.board = None
            elif idle < 700 and time.monotonic() - self.forced > 1.5:
                self.close_board()
            return self.again(150 if self.board else 1000)
        self.matrix.pause(self.covered() or bool(self.idle and self.idle.monitor_on() is False))
        limit = self.cfg["idle_minutes"] * 60000
        if not limit or rest < limit:
            self.blocked = False
        elif not self.blocked:
            # Do not disturb full screen video, check again later.
            if not self.fullscreen():
                self.open_board()
                return self.again(150)
        return True

    def again(self, delay):
        GLib.timeout_add(delay, self.watch)
        return False

    def open_board(self, view=None):
        if subprocess.run(["pgrep", "-x", "i3lock"], stdout=subprocess.DEVNULL).returncode == 0:
            return  # Never put anything above the lock screen.
        self.transition("۞")
        self.forced = time.monotonic()
        view = view or self.cfg["idle_view"]
        if view in SCENES:
            self.full.speed, self.full.fps = self.matrix.speed, self.matrix.fps
            self.full.choose(view, self.cfg["color"] if self.cfg["color"] in PALETTES else "gold")
            self.full.open()
            self.board = self.full
            return

    def close_board(self):
        board, self.board, self.blocked = self.board, None, True
        board.terminate()
        GLib.timeout_add(1500, lambda: (board.poll() is None and board.kill(), False)[1])
        self.transition("۞", -1)

    def show_now(self):
        if self.board:
            return True
        if not self.board:
            wish = RUNTIME / "dm-show"
            try:
                view = wish.read_text().strip()
                wish.unlink()
            except OSError:
                view = None
            if view and view.startswith("transition:"):
                kind, self.fx.kind = self.fx.kind, view.split(":")[1]
                self.fx.play(str(self.number + 1).translate(DIGITS))
                self.fx.kind = kind
                return True
            self.open_board(view if view in VIEWS else None)
            if self.board:
                self.again(150)
        return True

    def quit(self):
        if self.board:
            self.board.terminate()
        Gtk.main_quit()
        return False


def settings():
    import cockpit as ck
    ck.style(b".wahl {padding:16px 10px;min-width:150px} .wahl label {font-size:12px}")
    cfg = load()
    win = Gtk.Window(title="Background and Animation")
    win.set_type_hint(Gdk.WindowTypeHint.DIALOG)
    win.set_position(Gtk.WindowPosition.CENTER)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda _, e: win.destroy() if e.keyval == Gdk.KEY_Escape else None)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=28)
    ck.fitted(win, box)

    def label(text, cls):
        item = Gtk.Label(label=text, xalign=0)
        item.get_style_context().add_class(cls)
        box.add(item)

    groups = {}

    def choice(options, key, *_):
        """Buttons with exactly one active, also across rows."""
        row, buttons = Gtk.Box(spacing=8, homogeneous=True), groups.setdefault(key, {})

        def pressed(button, name):
            if button.get_active():
                save(**{key: name})
                for other, item in buttons.items():
                    if other != name:
                        item.set_active(False)
            elif load()[key] == name:
                button.set_active(True)
        for name, text in options.items():
            buttons[name] = Gtk.ToggleButton(label=text, active=cfg[key] == name)
            buttons[name].get_style_context().add_class("wahl")
            row.add(buttons[name])
        for name in options:
            buttons[name].connect("toggled", pressed, name)
        box.add(row)

    label("BACKGROUND", "titel")
    choice(VIEWS, "background")
    label("THEME", "abschnitt")
    choice(COLORS, "color")
    label("SPEED", "abschnitt")
    speed = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 20, 300, 10)
    speed.set_draw_value(False)
    speed.set_value(cfg["speed"])
    speed.connect("value-changed", lambda s: save(speed=int(s.get_value())))
    box.add(speed)
    label("WHEN IDLE", "titel")
    choice(VIEWS, "idle_view")
    row = Gtk.Box(spacing=12)
    on = Gtk.CheckButton(label="Show after")
    minutes = Gtk.SpinButton.new_with_range(1, 120, 1)
    minutes.set_value(cfg["idle_minutes"] or 5)
    on.set_active(bool(cfg["idle_minutes"]))

    def idle(*_):
        minutes.set_sensitive(on.get_active())
        save(idle_minutes=minutes.get_value_as_int() if on.get_active() else 0)

    minutes.set_sensitive(on.get_active())
    on.connect("toggled", idle)
    minutes.connect("value-changed", idle)
    for item in (on, minutes, Gtk.Label(label="minutes without input")):
        row.add(item)
    box.add(row)
    label("Not during full screen video or while sound is playing.", "leise")
    label("TRANSITION", "titel")
    kinds = list(transitions.LABELS.items())
    for part in (dict(kinds[:4]), dict(kinds[4:])):
        choice(part, "transition", kinds)
    label("TRANSITION SPEED", "abschnitt")
    pace = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 40, 250, 10)
    pace.set_draw_value(False)
    pace.set_value(cfg["transition_speed"])
    pace.connect("button-release-event", lambda s, _: save(transition_speed=int(s.get_value())))
    box.add(pace)
    moves = Gtk.CheckButton(label="Animate workspace switches")
    moves.set_active(cfg["transitions"])
    moves.connect("toggled", lambda b: save(transitions=b.get_active()))
    box.add(moves)
    buttons = Gtk.Box(spacing=10, margin_top=8)
    for text, action, cls in (("SHOW NOW", lambda *_: (win.destroy(), now()), "haupt"),
                              ("DONE", lambda *_: win.destroy(), "")):
        button = Gtk.Button(label=text)
        if cls:
            button.get_style_context().add_class(cls)
        button.connect("clicked", action)
        buttons.pack_start(button, True, True, 0)
    box.add(buttons)
    win.show_all()
    Gtk.main()


def now(view=None):
    if view:
        (RUNTIME / "dm-show").write_text(view)
    try:
        os.kill(int((RUNTIME / "desert-matrix-scene.lock").read_text()), signal.SIGUSR1)
    except (OSError, ValueError):
        sys.exit("The scene service is not running.")


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command in VIEWS:
        return save(background=command)
    if command == "toggle":
        order = list(VIEWS)
        here = load()["background"]
        return save(background=order[(order.index(here) + 1) % len(order)] if here in order else order[0])
    if command == "now":
        return now()
    if command == "show" and len(sys.argv) == 3 and sys.argv[2] in VIEWS:
        return now(sys.argv[2])
    if command == "transition" and len(sys.argv) == 3 and sys.argv[2] in transitions.LABELS:
        return now("transition:" + sys.argv[2])
    if not Gtk.init_check()[0]:
        sys.exit("No display found.")
    if command == "settings":
        return settings()
    if command:
        sys.exit(__doc__)
    lock = open(RUNTIME / "desert-matrix-scene.lock", "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("The scene service is already running.")
    signal.signal(signal.SIGUSR1, signal.SIG_IGN)  # until the scene is ready
    lock.truncate(0)
    lock.write(str(os.getpid()))
    lock.flush()
    scene = Scene()
    Gtk.main()
    del scene


if __name__ == "__main__":
    main()
