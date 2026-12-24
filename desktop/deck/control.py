"""Control center above the bottom bar. Usage: control.py  or  control.py volume +5"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import cockpit as ck  # noqa: E402
import devices  # noqa: E402
from cockpit import Gdk, GLib, Gtk, cairo  # noqa: E402



def volume(step):
    control = devices.volume()
    if control:
        value = max(0, min(100, control[0] + step))
        control[1](value)
        subprocess.run(["notify-send", "-a", "Desert Matrix", "-h", "string:x-canonical-private-synchronous:dm-ton",
                        "-t", "1200", "-h", f"int:value:{value}", "Volume", f"{value} %"], stderr=subprocess.DEVNULL)


def display_tool():
    return ("arandr",) if shutil.which("arandr") else ("xfce4-display-settings",)


class Center(Gtk.Window):
    WIDTH = 460

    def __init__(self):
        super().__init__(title="Control Center")
        ck.style(b"window {background:transparent} .kachel {padding:12px 8px;min-height:44px} .kachel label {font-size:11px}")
        ck.rgba_window(self)
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_skip_taskbar_hint(True)
        self.set_keep_above(True)
        self.set_default_size(self.WIDTH, 10)
        self.connect("draw", self.paint)
        self.connect("key-press-event", lambda _, e: self.leave() if e.keyval == Gdk.KEY_Escape else None)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9, margin=24)
        self.add(self.box)
        self.pending = {}
        title = self.label("CONTROL CENTER", "titel")
        title.set_margin_bottom(4)
        control = devices.volume()
        if control:
            self.slider("VOLUME", control[0], 0, control[1])
        light = devices.brightness()
        if light:
            self.slider("BRIGHTNESS", light[0], 5, light[1])
        self.scene = self.read("scene.json", {"background": "matrix", "transitions": True, "speed": 100})
        self.slider("ANIMATION SPEED", self.scene["speed"], 20,
                    lambda v: self.later("speed", v), 300)
        self.label("BACKGROUND", "abschnitt")
        views, group = Gtk.Box(spacing=7, homogeneous=True), {}

        def pick(button, name):
            if button.get_active():
                self.scene["background"] = name
                ck.python(ck.SCENE, name)
                for other, item in group.items():
                    if other != name:
                        item.set_active(False)
            elif self.scene["background"] == name:
                button.set_active(True)
        options = [("matrix", "RAIN"), ("code", "CODE"), ("salah", "PRAYER"), ("orbit", "ORBIT")]
        for name, text in options:
            group[name] = Gtk.ToggleButton(label=text, active=self.scene["background"] == name)
            group[name].get_style_context().add_class("kachel")
            views.add(group[name])
        for name, item in group.items():
            item.connect("toggled", pick, name)
        self.box.add(views)
        self.label("THEME", "abschnitt")
        colors = Gtk.Box(spacing=7, homogeneous=True)
        for name, (label, palette) in ck.themes.themes().items():
            dot = Gtk.DrawingArea()
            dot.set_size_request(38, 26)
            dot.connect("draw", self.on_dot, palette, name)
            holder = Gtk.EventBox(tooltip_text=label)
            holder.add(dot)
            holder.connect("button-press-event", lambda _w, _e, n=name: (self.store(color=n), self.leave()))
            colors.add(holder)
        self.box.add(colors)
        self.label("SWITCHES", "abschnitt")
        self.switch("Azan at prayer times", self.read("azan.json", {"enabled": True})["enabled"],
                    lambda on: ck.python(ck.AZAN, "on" if on else "off"))
        self.switch("Workspace transitions", self.scene["transitions"],
                    lambda on: self.store(transitions=on))
        self.label("OPEN", "abschnitt")
        grid = Gtk.Grid(column_spacing=7, row_spacing=7, column_homogeneous=True)
        self.box.add(grid)
        for i, (name, args) in enumerate((
                ("WIFI", ("/usr/bin/python3", "-B", Path(__file__).with_name("wifi.py"))), ("BLUETOOTH", ("blueman-manager",)),
                ("DISPLAY", display_tool()),
                ("AZAN", ("/usr/bin/python3", "-B", ck.AZAN, "settings")),
                ("IDLE", ("/usr/bin/python3", "-B", ck.SCENE, "settings")), ("SESSION", ("/usr/bin/python3", "-B", Path(__file__).with_name("launcher.py"), "session")))):
            button = Gtk.Button(label=name)
            button.get_style_context().add_class("kachel")
            button.connect("clicked", lambda _, a=args: (ck.run(*a), self.leave()))
            grid.attach(button, i % 3, i // 3, 1, 1)
        self.connect("map-event", lambda *_: GLib.timeout_add(40, self.place))
        self.connect("focus-out-event", lambda *_: self.leave())
        self.connect("destroy", Gtk.main_quit)
        self.began = time.monotonic()
        self.set_opacity(0)
        self.show_all()

    @staticmethod
    def on_dot(area, c, palette, name):
        w, h = area.get_allocated_width(), area.get_allocated_height()
        ck.cut(c, 1, 1, w - 2, h - 2, 8)
        shade = cairo.LinearGradient(0, 0, w, 0)
        shade.add_color_stop_rgb(0, *palette[2])
        shade.add_color_stop_rgb(1, *palette[0])
        c.set_source(shade)
        c.fill()
        if name == ck.THEME:
            c.set_source_rgb(*palette[1])
            c.rectangle(6, h - 5, w - 12, 3)
            c.fill()

    def label(self, value, cls):
        item = Gtk.Label(label=value, xalign=0)
        item.get_style_context().add_class(cls)
        self.box.add(item)
        return item

    def slider(self, name, value, low, action, high=100):
        head = Gtk.Box()
        title, number = Gtk.Label(label=name, xalign=0), Gtk.Label(label=f"{round(value)} %")
        title.get_style_context().add_class("abschnitt")
        head.pack_start(title, True, True, 0)
        head.pack_end(number, False, False, 0)
        self.box.add(head)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, 1)
        scale.set_draw_value(False)
        scale.set_value(value)

        def changed(widget):
            number.set_text(f"{round(widget.get_value())} %")
            if widget.get_sensitive():
                action(round(widget.get_value()))
        scale.connect("value-changed", changed)
        self.box.add(scale)
        return scale

    def switch(self, name, on, action):
        row = Gtk.Box()
        row.pack_start(Gtk.Label(label=name, xalign=0), True, True, 0)
        item = Gtk.Switch(active=on, valign=Gtk.Align.CENTER)
        item.connect("notify::active", lambda w, _: action(w.get_active()))
        row.pack_end(item, False, False, 0)
        self.box.add(row)

    @staticmethod
    def read(name, default):
        try:
            return {**default, **json.loads((ck.CONFIG / name).read_text())}
        except (OSError, ValueError):
            return default

    def store(self, **values):
        code = "import sys,json;sys.path.insert(0,sys.argv[1]);import scene;scene.save(**json.loads(sys.argv[2]))"
        ck.run("/usr/bin/python3", "-B", "-c", code, ck.SCENE.parent, json.dumps(values))

    def later(self, key, value):
        """Wait until the slider rests. Monitors are slow."""
        if key in self.pending:
            GLib.source_remove(self.pending[key])

        def send():
            del self.pending[key]
            self.store(**{key: value})
            return False
        self.pending[key] = GLib.timeout_add(180, send)

    def place(self):
        geo, (_, h) = ck.monitor(), self.get_size()
        p = ck.ease((time.monotonic() - self.began - .04) / .28)
        self.move(geo.x + 10, round(geo.y + geo.height - 56 - h + (1 - p) * 70))
        self.set_opacity(p)
        return p < 1

    def paint(self, _, c):
        ck.clear(c)
        w, h = self.get_allocated_width(), self.get_allocated_height()
        ck.panel(c, 1, 1, w - 2, h - 2, 22, .18, (.045, .032, .02, .97))
        c.set_source_rgba(*ck.GOLD, .9)
        c.rectangle(24, h - 3, 120, 2)
        c.fill()
        return False

    def leave(self):
        # Wait long enough for a slider that was just moved.
        GLib.timeout_add(220 if self.pending else 60, lambda: (self.destroy(), False)[1])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "volume":
        volume(int(sys.argv[2]))
    else:
        guard = ck.toggle("zentrale")
        center = Center()
        ck.on_term(Gtk.main_quit)
        Gtk.main()
