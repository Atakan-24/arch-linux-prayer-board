"""Shared look for bars, launcher, control center, Quran and prayer call."""
import fcntl
import os
import random
import signal
import subprocess
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
gi.require_version("Rsvg", "2.0")
import cairo  # noqa: E402
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo, Rsvg  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import themes  # noqa: E402

HOME = Path.home()
KAIRO = HOME / ".local/share/desert-matrix/prayer"
SCENE = HOME / ".local/share/desert-matrix/scene/scene.py"
AZAN = HOME / ".local/share/desert-matrix/azan/azan.py"
CONFIG = HOME / ".config/desert-matrix"
ART = Path(os.environ.get("DM_ART", HOME / ".local/share/desert-matrix/boot/theme"))
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
THEME = themes.current()
PALETTES = {name: colors for name, (_, colors) in themes.themes().items()}
GOLD, PALE, SAND = PALETTES[THEME]
DARK, EDGE, RED = (.055, .039, .024), (.42, .32, .20), (1, .36, .30)
if THEME != "gold":
    DARK, EDGE = tuple(v * .05 for v in GOLD), tuple(v * .42 for v in GOLD)
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
MONO, ARAB = "JetBrains Mono", "Amiri"
NOISE = "#%&@$?<>/01"

ICONS = {
    "power": "M12 3v9M6 6a8.5 8.5 0 1 0 12 0",
    "user": "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8M4 21c0-9 16-9 16 0",
    "apps": "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
    "lock": "M6 11h12v9H6zM8 11V8a4 4 0 0 1 8 0v3",
    "moon": "M19 15A8 8 0 1 1 10 4a7 7 0 0 0 9 11",
    "bell": "M6 17V11a6 6 0 0 1 12 0v6l2 2H4zM10 21h4M12 3v2",
    "belloff": "M6 17V11a6 6 0 0 1 9-5M18 11v6l2 2H8M10 21h4M4 4l16 16",
    "rain": "M5 3v7M5 14v4M10 6v9M10 19v2M15 3v5M15 12v8M20 7v7M20 18v3",
    "sun": "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1 1M18 18l1 1M19 5l-1 1M6 18l-1 1",
    "sound": "M4 9v6h4l5 4V5L8 9zM17 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12",
    "wifi": "M2 9a15 15 0 0 1 20 0M5 13a10 10 0 0 1 14 0M9 17a4 4 0 0 1 6 0M12 20v.1",
    "bluetooth": "M7 7l10 10-5 4V3l5 4L7 17",
    "photo": "M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
    "screen": "M3 5h18v11H3zM9 20h6M12 16v4",
    "settings": "M4 7h10M18 7h2M4 17h2M10 17h10M16 5v4M8 15v4",
    "sleep": "M5 6h6l-6 7h6M14 11h5l-5 6h5",
    "logout": "M10 4H5v16h5M14 8l4 4-4 4M18 12H9",
    "restart": "M20 12a8 8 0 1 1-3-6M20 3v5h-5",
    "plus": "M12 6v12M6 12h12",
    "minus": "M6 12h12",
    "play": "M7 4l13 8-13 8z", "pause": "M8 5v14M16 5v14",
    "prev": "M18 5l-9 7 9 7zM6 5v14", "next": "M6 5l9 7-9 7zM18 5v14",
    "repeat": "M5 11V8h13l-3-3M19 13v3H6l3 3", "eye": "M2 12c5-8 15-8 20 0-5 8-15 8-20 0M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
    "check": "M4 12l5 5L20 6", "close": "M6 6l12 12M18 6L6 18",
}
_icons = {}
_children = []


def icon(name, size, color=GOLD):
    key = (name, size, color)
    if key not in _icons:
        rgb = "#" + "".join(f"{round(v * 255):02x}" for v in color)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="{size}" height="{size}">'
               f'<path d="{ICONS[name]}" fill="none" stroke="{rgb}" stroke-width="1.7" '
               'stroke-linecap="square" stroke-linejoin="miter"/></svg>')
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
        box = Rsvg.Rectangle()
        box.x = box.y = 0
        box.width = box.height = size
        Rsvg.Handle.new_from_data(svg.encode()).render_document(cairo.Context(surface), box)
        _icons[key] = surface
    return _icons[key]


def cut(c, x, y, w, h, r=9):
    """Rectangle with cut corners, top left and bottom right."""
    r = min(r, h / 2, w / 2)
    c.new_path()
    for px, py in ((x + r, y), (x + w, y), (x + w, y + h - r), (x + w - r, y + h), (x, y + h), (x, y + r)):
        c.line_to(px, py)
    c.close_path()


def panel(c, x, y, w, h, r=9, glow=0.0, fill=(*DARK, .92), edge=None):
    """Surface with a thin edge. glow 0..1 lights both up."""
    cut(c, x + .5, y + .5, w - 1, h - 1, r)
    if THEME != "gold" and max(fill[:3]) < .1:
        fill = (*(v * max(fill[:3]) for v in GOLD), fill[3])
    c.set_source_rgba(*fill)
    c.fill_preserve()
    if glow > .01:
        shade = cairo.LinearGradient(0, y, 0, y + h)
        shade.add_color_stop_rgba(0, *GOLD, .05 * glow)
        shade.add_color_stop_rgba(1, *GOLD, .30 * glow)
        c.set_source(shade)
        c.fill_preserve()
    base = edge or EDGE
    c.set_source_rgba(*(a + (b - a) * glow for a, b in zip(base, GOLD)), .75 + .25 * glow)
    c.set_line_width(1)
    c.stroke()


def layout(c, text, size, font=MONO, weight="Bold", spacing=0, width=None, center=False):
    item = PangoCairo.create_layout(c)
    desc = Pango.FontDescription(f"{font} {weight}")
    desc.set_absolute_size(size * Pango.SCALE)
    item.set_font_description(desc)
    if spacing:
        attrs = Pango.AttrList()
        attrs.insert(Pango.attr_letter_spacing_new(int(spacing * Pango.SCALE)))
        item.set_attributes(attrs)
    if width:
        item.set_width(int(width * Pango.SCALE))
        item.set_ellipsize(Pango.EllipsizeMode.END)
    if center:
        item.set_alignment(Pango.Alignment.CENTER)
    item.set_text(text, -1)
    return item


def text(c, value, x, y, size, color=GOLD, alpha=1.0, anchor=0.0, middle=True, **kw):
    """anchor 0 left, .5 center, 1 right. y is the middle of the line."""
    item = layout(c, value, size, **kw)
    w, h = item.get_pixel_size()
    c.move_to(x - (kw.get("width") or w) * anchor, y - (h / 2 if middle else 0))
    c.set_source_rgba(*color, max(0, min(1, alpha)))
    PangoCairo.show_layout(c, item)
    return w


def tint(image, theme=None):
    """Recolor a gold image to the theme, brightness stays."""
    theme = theme or THEME
    if theme == "gold":
        return image
    result = cairo.ImageSurface(cairo.FORMAT_ARGB32, image.get_width(), image.get_height())
    c = cairo.Context(result)
    c.set_source_surface(image)
    c.paint()
    c.set_operator(cairo.OPERATOR_HSL_COLOR)
    c.set_source_rgb(*PALETTES[theme][0])
    c.paint()
    c.set_operator(cairo.OPERATOR_DEST_IN)
    c.set_source_surface(image)
    c.paint()
    return result


def scramble(word, progress):
    """Text that decrypts from left to right."""
    done = int(progress * (len(word) + 3)) - 3
    return "".join(ch if i <= done or ch == " " else random.choice(NOISE) for i, ch in enumerate(word))


def clamp(v):
    return max(0.0, min(1.0, v))


def ease(v):
    return 1 - (1 - clamp(v)) ** 3


def back(v):
    """Small overshoot at the end."""
    v = clamp(v) - 1
    return 1 + 2.3 * v ** 3 + 1.3 * v ** 2


def rgba_window(window):
    window.set_app_paintable(True)
    visual = window.get_screen().get_rgba_visual()
    if visual:
        window.set_visual(visual)


def clear(c):
    c.set_operator(cairo.OPERATOR_SOURCE)
    c.set_source_rgba(0, 0, 0, 0)
    c.paint()
    c.set_operator(cairo.OPERATOR_OVER)


def fitted(window, box):
    """Put the content into the window and scroll if the screen is too small."""
    roll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True)
    roll.set_max_content_height(monitor().height - 130)
    roll.add(box)
    window.add(roll)


def owner():
    """Name on lock screen and code wall: owner.txt, else the user name."""
    try:
        return (CONFIG / "owner.txt").read_text().strip()[:28].upper() or "ARCH"
    except OSError:
        return os.environ.get("USER", "arch").upper()


def monitor():
    display = Gdk.Display.get_default()
    return (display.get_primary_monitor() or display.get_monitor(0)).get_geometry()


def run(*args):
    """Start a detached program and reap finished children."""
    _children[:] = [p for p in _children if p.poll() is None]
    try:
        _children.append(subprocess.Popen([str(a) for a in args], stdin=subprocess.DEVNULL, start_new_session=True,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    except OSError as error:
        print("Could not start:", error, file=sys.stderr)


def python(*args):
    run("/usr/bin/python3", "-B", *args)


def toggle(name):
    """One instance only. A second call closes the open window."""
    handle = open(RUNTIME / f"dm-{name}.lock", "a+")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.seek(0)
        pid = handle.read().strip()
        if pid.isdigit():
            os.kill(int(pid), signal.SIGTERM)
        sys.exit(0)
    handle.truncate(0)
    handle.write(str(os.getpid()))
    handle.flush()
    return handle


def on_term(callback):
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: (callback(), False)[1])


CSS = b"""
* {font-family:"JetBrains Mono";text-shadow:none;-gtk-icon-shadow:none}
window,dialog,.flaeche {background-color:#0e0a06;color:#f3dfbd}
label {color:#f3dfbd} .titel {color:#f1cf98;font-weight:800;font-size:17px;letter-spacing:4px}
.leise,.leise label {color:#b88a4d;font-size:12px} .abschnitt {color:#b88a4d;font-weight:800;font-size:11px;letter-spacing:3px}
button {color:#f1cf98;border:none;box-shadow:none;border-radius:0;padding:9px 15px;background-color:transparent;
 background-image:linear-gradient(135deg,transparent 7px,#2a1e10 7px),linear-gradient(315deg,transparent 7px,#2a1e10 7px);
 background-size:51% 100%;background-position:left,right;background-repeat:no-repeat;transition:none}
button label {color:#f1cf98;font-weight:700}
button:hover {background-image:linear-gradient(135deg,transparent 7px,#4a361c 7px),linear-gradient(315deg,transparent 7px,#4a361c 7px)}
button:checked,button.haupt {background-image:linear-gradient(135deg,transparent 7px,#f1cf98 7px),linear-gradient(315deg,transparent 7px,#f1cf98 7px)}
button:checked label,button.haupt label {color:#1c1208} button.haupt:hover {background-image:linear-gradient(135deg,transparent 7px,#fff2d6 7px),linear-gradient(315deg,transparent 7px,#fff2d6 7px)}
button:disabled {opacity:.45}
scale {padding:6px 4px} scale trough {background:#2a1e10;border:none;min-height:4px;border-radius:0}
scale highlight {background:#f1cf98;border:none;border-radius:0} scale slider {background:#fff2d6;border:none;box-shadow:0 0 9px #f1cf98;border-radius:0;min-width:7px;min-height:17px;margin:-7px 0}
entry,spinbutton {background:#17100a;color:#f1cf98;border:1px solid #6d5434;border-radius:0;box-shadow:none;caret-color:#f1cf98;padding:7px 10px}
spinbutton entry,spinbutton button {border:none;background-image:none} entry:focus {border-color:#f1cf98}
combobox button.combo {padding:7px 12px} menu {background:#120d08;border:1px solid #6d5434;padding:4px} menuitem {padding:7px 13px;color:#f3dfbd} menuitem:hover {background:#3a2a16}
check,radio {background:#17100a;border:1px solid #8a6a40;border-radius:0;box-shadow:none;color:#1c1208;min-width:16px;min-height:16px} check:checked,radio:checked {background:#f1cf98;border-color:#f1cf98}
switch {background:#2a1e10;border:1px solid #6d5434;border-radius:0;box-shadow:none} switch:checked {background:#c79a5c} switch slider {background:#f1cf98;border:none;border-radius:0;box-shadow:none;min-width:20px;min-height:18px}
scrollbar {background:transparent;border:none} scrollbar slider {background:#5b452b;border:none;border-radius:0;min-width:5px} scrollbar slider:hover {background:#f1cf98}
tooltip {background:#120d08;border:1px solid #6d5434}
"""


def style(extra=b""):
    provider = Gtk.CssProvider()
    provider.load_from_data(themes.recolor(CSS + extra, THEME))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, 900)
