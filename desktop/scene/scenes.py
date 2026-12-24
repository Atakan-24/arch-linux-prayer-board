"""The animated scenes: rain, code wall and prayer orbit.

Every scene has reset(), step(dt) and draw(c). Expensive parts are prepared
as X11 surfaces, a frame only composites them.
"""
import html
import keyword
import math
import os
import random
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
sys.path[:0] = [str(HOME / ".local/share/desert-matrix/deck"), str(HOME / ".local/share/desert-matrix/prayer")]
import cockpit as ck  # noqa: E402
from cockpit import PangoCairo, cairo  # noqa: E402

ART = Path(os.environ.get("DM_ART", HOME / ".local/share/desert-matrix/boot/theme"))
PALETTES = ck.PALETTES
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
PRAYERS = {"Imsak": "إمساك", "Fajr": "الفجر", "Sunrise": "الشروق", "Dhuhr": "الظهر", "Asr": "العصر",
           "Maghrib": "المغرب", "Isha": "العشاء"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def city_now():
    """Local time of the city the timetable belongs to."""
    try:
        import data
        return datetime.now(data.ZONE)
    except Exception:
        return datetime.now()


def clamp(v):
    return max(0.0, min(1.0, v))


def ease(v):
    return 1 - (1 - clamp(v)) ** 3


def paint(c, sprite, x, y, alpha=1.0):
    if alpha > 0.004:
        c.set_source_surface(sprite[0], round(x), round(y))
        c.paint_with_alpha(min(1.0, alpha))


class Sprites:
    """Loads images as X11 surfaces, so the GPU composites them."""

    def __init__(self, window, scale, palette="gold"):
        self.window, self.scale, self.palette, self.cache = window, scale, palette, {}

    def fit(self, image, tint=True):
        image = ck.tint(image, self.palette) if tint else image
        w = max(1, round(image.get_width() * self.scale))
        h = max(1, round(image.get_height() * self.scale))
        surface = self.window.create_similar_surface(cairo.Content.COLOR_ALPHA, w, h)
        c = cairo.Context(surface)
        c.scale(w / image.get_width(), h / image.get_height())
        c.set_source_surface(image)
        c.paint()
        return surface, w, h

    def get(self, name):
        if name not in self.cache:
            image = cairo.ImageSurface.create_from_png(str(ART / f"{name}.png"))
            self.cache[name] = self.fit(image, name != "dunkel")
        return self.cache[name]

    def glyph(self, text, size):
        key = (text, size)
        if key not in self.cache:
            image = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(size * 1.5), int(size * 1.5))
            c = cairo.Context(image)
            layout = ck.layout(c, text, size, font="Amiri")
            ink, _ = layout.get_pixel_extents()
            c.translate(size * .75 - ink.x - ink.width / 2, size * .75 - ink.y - ink.height / 2)
            shade = cairo.LinearGradient(0, ink.y, 0, ink.y + ink.height)
            shade.add_color_stop_rgb(0, *PALETTES["gold"][1])
            shade.add_color_stop_rgb(1, .80, .58, .32)
            c.set_source(shade)
            PangoCairo.show_layout(c, layout)
            self.cache[key] = self.fit(image)
        return self.cache[key]


class Logo:
    """Arch logo made of digit rows: assembles itself and glitches now and then."""

    def __init__(self, window, scale, palette):
        self.art, self.scale = Sprites(window, scale, palette), scale
        self.color = PALETTES[palette]
        self.reset()

    def reset(self):
        self.t, self.left, self.next = 0.0, 0.0, 3.5
        self.rows = [(random.uniform(-700, 700), (23 - i) * .014 + random.random() * .12) for i in range(23)]
        self.jump = {}

    def step(self, dt):
        self.t += dt
        self.left = max(0.0, self.left - dt)
        if self.t > self.next:
            self.left, self.next = random.uniform(.18, .5), self.t + random.uniform(2.5, 7)
        if self.left:
            self.jump = {i: random.uniform(-70, 70) for i in range(23) if random.random() > .62}

    def draw(self, c, cx, cy):
        """Centers the logo at cx, cy."""
        s, t = self.scale, self.t
        size = 460 * s
        x, y = cx - size / 2, cy - size / 2
        paint(c, self.art.get("schein"), x - 60 * s, y - 60 * s, clamp((t - 1) * 3) * (.72 + .28 * math.sin(t * 1.6)))
        for i, (start, wait) in enumerate(self.rows):
            p = (t - .15 - wait) / .75
            dx = start * s * (1 - ease(p))
            row, ry = self.art.get(f"logo{i}"), y + i * 20 * s
            if self.left and i in self.jump:
                dx = self.jump[i] * s
                paint(c, row, x - dx * 1.4, ry, .35)
            paint(c, row, x + dx, ry, clamp(p * 2))
        if self.left:
            for _ in range(5):
                c.set_source_rgba(*random.choice(self.color[:2]), random.uniform(.15, .7))
                c.rectangle(x + random.random() * size, y + random.random() * size, random.uniform(20, 170) * s,
                            random.choice((2, 3, 7)) * s)
                c.fill()
        paint(c, self.art.get("blitz"), x, y, clamp(1 - abs(t - 1.35) / .35))

    def title(self, c, cx, y, width=44):
        """DESERT MATRIX in single letters that decrypt."""
        s = self.scale
        step = width * s
        for i in range(13):
            if i == 6:
                continue
            ready = 1.2 + i * .09
            if self.t > ready and not (self.left and random.random() > .8):
                name = f"titel{i}"
            elif self.t > ready - .45:
                name = f"wirr{random.randrange(6)}"
            else:
                continue
            paint(c, self.art.get(name), cx - 6.5 * step + i * step, y)


class Rain:
    def __init__(self, art, width, height, gap=40, strength=1.0):
        self.art, self.w, self.h, self.gap, self.strength = art, width, height, gap, strength
        self.reset()

    def reset(self):
        s, self.drops = self.art.scale, []
        for i in range(int(self.w / (self.gap * s))):
            sprite = self.art.get(f"regen{random.randrange(10)}")
            self.drops.append([sprite, (i * self.gap + random.random() * 14) * s,
                               random.uniform(-sprite[2], self.h * .9), random.uniform(100, 330) * s,
                               random.uniform(.28, .8) * self.strength])

    def step(self, dt):
        for d in self.drops:
            d[2] += d[3] * dt
            if d[2] > self.h:
                d[2] = -d[0][2] - random.random() * 200 * self.art.scale
                d[3] = random.uniform(100, 330) * self.art.scale

    def draw(self, c, alpha=1.0):
        for sprite, x, y, _, a in self.drops:
            paint(c, sprite, x, y, a * alpha)


class Scene:
    FPS = 60  # upper limit, so heavy scenes stay cheap

    def __init__(self, window, width, height, palette):
        self.window, self.w, self.h, self.palette = window, width, height, palette
        self.s = min(width / 1920, height / 1080)
        self.main, self.pale, self.sand = PALETTES[palette]
        self.art = Sprites(window, self.s, palette)
        self.t = 0.0

    def reset(self):
        self.t = 0.0

    def base(self, c):
        c.set_source_rgb(*(v * .018 for v in self.main))
        c.paint()

    def beam(self, c):
        beam = self.art.get("strahl")
        y = (self.t * 150 * self.s) % (self.h * 2.2) - 100 * self.s
        if y < self.h:
            c.save()
            c.scale(self.w / beam[1], 1)
            paint(c, beam, 0, y, .55)
            c.restore()

    def text(self, c, value, x, y, size, color=None, alpha=1.0, anchor=0.0, **kw):
        return ck.text(c, value, x, y, size * self.s, color or self.main, alpha, anchor, **kw)

    def box(self, c, x, y, w, h, glow=0.0, fill=.84, cut=14):
        """Panel with cut corners in the scene color."""
        ck.cut(c, x + .5, y + .5, w - 1, h - 1, cut * self.s)
        c.set_source_rgba(*(v * .03 for v in self.main), fill)
        c.fill_preserve()
        if glow:
            c.set_source_rgba(*self.main, .16 * glow)
            c.fill_preserve()
        c.set_source_rgba(*self.main, .26 + .7 * glow)
        c.set_line_width(1)
        c.stroke()


class Matrix(Scene):
    """The boot splash as a scene: rain and Arch logo."""

    def __init__(self, *args):
        super().__init__(*args)
        self.rain, self.logo = Rain(self.art, self.w, self.h), Logo(self.window, self.s, self.palette)

    def reset(self):
        super().reset()
        self.rain.reset()
        self.logo.reset()

    def step(self, dt):
        self.t += dt
        self.rain.step(dt)
        self.logo.step(dt)

    def draw(self, c):
        s, cx = self.s, self.w / 2
        self.base(c)
        self.rain.draw(c, clamp(self.t * 2))
        dark, cy = self.art.get("dunkel"), self.h * .17 + 230 * s
        paint(c, dark, cx - dark[1] / 2, cy - dark[2] * .42)
        self.logo.draw(c, cx, cy)
        self.logo.title(c, cx, cy + 264 * s)
        sub = self.art.get("start")
        paint(c, sub, cx - sub[1] / 2, cy + 340 * s, clamp((self.t - 2.3) * 2))
        self.beam(c)


# ---------- code wall ----------
SOURCES = [("deck.py", HOME / ".local/share/desert-matrix/deck/deck.py"),
           ("scenes.py", Path(__file__)),
           ("cockpit.py", HOME / ".local/share/desert-matrix/deck/cockpit.py"),
           ("launcher.py", HOME / ".local/share/desert-matrix/deck/launcher.py"),
           ("scene.py", Path(__file__).with_name("scene.py")),
           ("transitions.py", Path(__file__).with_name("transitions.py")),
           ("azan.py", HOME / ".local/share/desert-matrix/azan/azan.py")]
TOKEN = re.compile(r'(?P<c>#.*$)|(?P<s>[rbf]?"[^"\n]*"|[rbf]?\'[^\'\n]*\')|(?P<n>\b\d[\d_.]*\b)|(?P<w>\b[A-Za-z_]\w*\b)')


def hexa(color, dim=1.0):
    return "#" + "".join(f"{round(255 * v * dim):02x}" for v in color)


def highlight(line, colors):
    """One line of Python as colored Pango markup."""
    out, last = [], 0
    for m in TOKEN.finditer(line):
        out.append(html.escape(line[last:m.start()]))
        word, kind = m[0], m.lastgroup
        if kind == "w":
            kind = "k" if keyword.iskeyword(word) else "f" if line[m.end():m.end() + 1] == "(" else ""
        shown = html.escape(word)
        out.append(f'<span foreground="{colors[kind]}">{shown}</span>' if kind else shown)
        last = m.end()
    return "".join(out) + html.escape(line[last:])


class Pane:
    """One pane of the code wall. The text is prerendered as a long strip."""

    LINE = 19

    def __init__(self, scene, title, x, y, w, h, lines, speed=70, numbers=True, loop=None):
        self.scene, self.title, self.loop = scene, title, loop
        self.x, self.y, self.w, self.h = (round(v * scene.s) for v in (x, y, w, h))
        self.speed, self.numbers = speed, numbers
        self.line = round(self.LINE * scene.s)
        self.load(lines)

    def load(self, lines):
        s = self.scene
        self.lines = lines[:150]
        self.strip = s.window.create_similar_surface(cairo.Content.COLOR_ALPHA, self.w, self.line * len(self.lines) + 4)
        c = cairo.Context(self.strip)
        colors = {"c": hexa(s.sand, .75), "s": hexa(s.sand, 1.25 if max(s.sand) < .79 else 1), "n": hexa(s.pale),
                  "k": hexa(s.pale), "f": hexa(s.main)}
        size, indent = 13.5 * s.s, (46 if self.numbers else 14) * s.s
        self.char = ck.layout(c, "0" * 50, size, weight="").get_pixel_size()[0] / 50
        self.indent = indent
        for i, line in enumerate(self.lines):
            if self.numbers:
                ck.text(c, f"{i + 1:>3}", 8 * s.s, i * self.line, 11 * s.s, s.sand, .55, middle=False, weight="")
            item = ck.layout(c, "", size, weight="Medium")
            item.set_markup(highlight(line, colors) if self.numbers else html.escape(line), -1)
            c.set_source_rgba(*s.main, .82)
            c.move_to(indent, i * self.line)
            PangoCairo.show_layout(c, item)
        self.row, self.col, self.wait, self.mark = 0, 0.0, 0.0, None

    def fill(self, count):
        """Start half written."""
        self.row = min(count, len(self.lines) - 1)

    def step(self, dt):
        if self.wait > 0:
            self.wait -= dt
            if self.wait <= 0:
                self.load(self.loop() if self.loop else self.lines)
            return
        line = self.lines[self.row]
        self.col = max(self.col, len(line) - len(line.lstrip()))
        self.col += dt * self.speed * (1.6 if random.random() > .3 else .2)
        if self.col >= len(line):
            if self.row + 1 >= len(self.lines):
                self.col, self.wait = len(line), 3.0
            else:
                self.row, self.col = self.row + 1, 0.0

    def draw(self, c, appear, jolt=0):
        if appear <= 0:
            return
        s = self.scene
        x, y, w, h, head = self.x + jolt, self.y, self.w, self.h, round(28 * s.s)
        show = round(h * ease(appear))
        c.save()
        c.rectangle(x, y + (h - show) / 2, w, show)
        c.clip()
        s.box(c, x, y, w, h)
        c.set_source_rgba(*s.main, .13)
        c.rectangle(x + 1, y + head, w - 2, 1)
        c.fill()
        s.text(c, ck.scramble(self.title, appear), x + 14 * s.s, y + head / 2, 11.5, s.sand, 1, spacing=1)
        for i in range(3):
            c.set_source_rgba(*(s.main if i == 2 else s.sand), .9 if i == 2 else .5)
            c.rectangle(x + w - (22 + i * 14) * s.s, y + head / 2 - 3, 7 * s.s, 7 * s.s)
            c.fill()
        view = h - head - 8
        fit = view // self.line
        top = max(0, self.row + 1 - fit) * self.line
        ty = y + head + 5
        c.rectangle(x, ty, w - 6, min(view, self.row * self.line - top + self.line))
        c.clip()
        done = self.row * self.line - top
        if self.mark is not None:  # highlighted line
            c.set_source_rgba(*s.main, .16 + .08 * math.sin(s.t * 3))
            c.rectangle(x + 1, ty + self.mark * self.line - top, w - 2, self.line)
            c.fill()
        c.save()
        c.rectangle(x, ty, w, done)
        c.rectangle(x, ty + done, self.indent + self.col * self.char, self.line)
        c.clip()
        c.set_source_surface(self.strip, x, ty - top)
        c.paint()
        c.restore()
        if s.t % 1 < .6 or not self.wait:
            c.set_source_rgba(*s.pale, .9)
            c.rectangle(x + self.indent + self.col * self.char + 1, ty + done + 1, self.char, self.line - 3)
            c.fill()
        c.restore()


def shell(command):
    try:
        return subprocess.run(command, shell=True, capture_output=True, text=True, timeout=4).stdout.strip()
    except subprocess.TimeoutExpired:
        return ""


class Code(Scene):
    """Code everywhere: the real source of this desktop, live readings and the Arch logo."""

    FPS = 20

    def __init__(self, *args):
        super().__init__(*args)
        self.texts = []
        for name, path in SOURCES:
            try:
                rows = [r.rstrip().replace("\t", "    ") for r in path.read_text().splitlines()]
                self.texts.append((name, [r for r in rows if r.strip()]))
            except OSError:
                continue
        self.texts = self.texts or [("empty", ["# no source found"])]
        self.logo = Logo(self.window, self.s * .92, self.palette)
        self.rain = Rain(self.art, self.w, self.h, 76, .55)
        self.wall = self.make_wall()
        raw = (ART / "logo8.png").read_bytes()
        dump = [f"{i:06x}  {raw[i:i + 8].hex(' ')}  {raw[i + 8:i + 16].hex(' ')}  "
                + "".join(chr(b) if 32 <= b < 127 else "." for b in raw[i:i + 16]) for i in range(0, min(len(raw), 2300), 16)]
        session = []
        for command in ("uname -sr", "pacman -Qq | wc -l", "uptime -p", "bspwm --version", "picom --version",
                        "ls ~/.local/share/desert-matrix/*/*.py | wc -l", "wc -l ~/.local/share/desert-matrix/*/*.py | tail -1"):
            session += ["❯ " + command, *[r.strip() for r in shell(command).splitlines()[:2]], ""]
        self.panes = [
            self.code_pane(0, 22, 66, 540, 560, 95),
            Pane(self, "xxd  arch-logo.png", 22, 640, 540, 374, dump, 260, False),
            self.code_pane(1, 1358, 66, 540, 420, 85),
            self.code_pane(2, 1358, 500, 540, 300, 60),
            Pane(self, "zsh  ~", 580, 772, 760, 242, session, 24, False)]
        for pane, count in zip(self.panes, (22, 30, 14, 9, 0)):
            pane.fill(count)
        self.live = [0.0] * 60
        self.stat, self.when, self.info = self.cpu(), 0.0, []
        self.measure()

    def code_pane(self, number, x, y, w, h, speed):
        state = [number, random.randrange(0, 40)]

        def more():
            name, rows = self.texts[state[0] % len(self.texts)]
            start = state[1] % max(1, len(rows) - 60)
            state[0] += 3
            state[1] = random.randrange(0, 200)
            pane.title = f"nvim  {name}"
            return rows[start:start + 150]
        pane = Pane.__new__(Pane)
        first = more()
        title = pane.title
        pane.__init__(self, title, x, y, w, h, first, speed, True, more)
        return pane

    def make_wall(self):
        """Faint code that drifts behind everything."""
        rows = [r for _, text in self.texts for r in text]
        width, line = round(480 * self.s), round(17 * self.s)
        result = []
        for i in range(4):
            count = self.h // line + 40
            surface = self.window.create_similar_surface(cairo.Content.COLOR_ALPHA, width, line * count)
            c = cairo.Context(surface)
            item = ck.layout(c, "\n".join(rows[(i * 331 + k) % len(rows)][:64] for k in range(count)), 12 * self.s, weight="")
            item.set_spacing(0)
            c.set_source_rgba(*self.main, 1)
            PangoCairo.show_layout(c, item)
            result.append((surface, i * width, line * count, random.uniform(9, 24)))
        return result

    @staticmethod
    def cpu():
        rows = Path("/proc/stat").read_text().splitlines()[1:]
        return [(sum(v), v[3] + v[4]) for v in (list(map(int, r.split()[1:9])) for r in rows if r.startswith("cpu"))]

    def measure(self):
        now = self.cpu()
        self.loads = [clamp(1 - (n[1] - o[1]) / max(1, n[0] - o[0])) for n, o in zip(now, self.stat)]
        self.stat = now
        self.live = self.live[1:] + [sum(self.loads) / max(1, len(self.loads))]
        mem = {r.split(":")[0]: int(r.split()[1]) for r in Path("/proc/meminfo").read_text().splitlines()}
        up = int(float(Path("/proc/uptime").read_text().split()[0]))
        self.info = [("KERNEL", os.uname().release), ("RAM", f"{(mem['MemTotal'] - mem['MemAvailable']) / 1048576:.1f} / "
                     f"{mem['MemTotal'] / 1048576:.0f} GB"), ("UPTIME", f"{up // 3600}h {up % 3600 // 60:02}m"),
                     ("LOAD", " ".join(f"{v:.2f}" for v in os.getloadavg()))]

    def reset(self):
        super().reset()
        self.logo.reset()

    def step(self, dt):
        self.t += dt
        self.rain.step(dt)
        self.logo.step(dt)
        for pane in self.panes:
            pane.step(dt)
        if self.t > self.when:
            self.when = self.t + 1
            self.measure()

    def draw(self, c):
        s, cx = self.s, self.w / 2
        self.base(c)
        for surface, x, height, speed in self.wall:
            c.set_source_surface(surface, x, -round(self.t * speed * s % (height - self.h)))
            c.paint_with_alpha(.13)
        self.rain.draw(c, clamp(self.t))
        dark = self.art.get("dunkel")
        paint(c, dark, cx - dark[1] / 2, 330 * s - dark[2] * .42, .9)
        self.logo.draw(c, cx, 330 * s)
        self.logo.title(c, cx, 575 * s)
        ready = clamp((self.t - 2.1) * 1.6)
        if ready:
            self.text(c, ck.scramble("ARCH LINUX  //  BSPWM  //  " + ck.owner(), ready), cx, 672 * s, 14, self.sand,
                      1, .5, spacing=2.5)
        for i, pane in enumerate(self.panes):
            jolt = random.randint(-9, 9) if self.logo.left and (i * 7 + int(self.t)) % 5 == 0 else 0
            pane.draw(c, (self.t - .2 - i * .16) / .45, jolt)
        self.system(c, clamp((self.t - 1.0) / .45))

    def system(self, c, appear):
        if not appear:
            return
        s = self.s
        x, y, w, h = 1358 * s, 814 * s, 540 * s, 200 * s
        c.save()
        c.rectangle(x, y, w * ease(appear), h)
        c.clip()
        self.box(c, x, y, w, h)
        for i, (name, value) in enumerate(self.info):
            self.text(c, name, x + 18 * s, y + (26 + i * 24) * s, 11, self.sand, spacing=1.5)
            self.text(c, value, x + 100 * s, y + (26 + i * 24) * s, 13, self.pale)
        for i, load in enumerate(self.loads[:12]):
            by, bw = y + (26 + i * 96 / max(4, min(12, len(self.loads)))) * s, 190 * s
            for k in range(20):
                c.set_source_rgba(*(self.pale if k > 15 else self.main), .95 if k < load * 20 else .13)
                c.rectangle(x + w - bw - 18 * s + k * bw / 20, by - 5 * s, bw / 20 - 2, 9 * s)
                c.fill()
        c.move_to(x + 14 * s, y + h - 12 * s)
        for i, v in enumerate(self.live):
            c.line_to(x + 14 * s + i * (w - 28 * s) / 59, y + h - (12 + 52 * v) * s)
        c.set_source_rgba(*self.main, .9)
        c.set_line_width(1.5)
        c.stroke()
        c.restore()


class Salah(Code):
    """Code wall with prayer times: as source on the left, hidden in the moving code in the center."""

    FPS = 18

    def __init__(self, *args):
        self.snap, self.stamp = None, None
        super().__init__(*args)
        s = self.s
        self.panes.pop()  # make room for the hidden clock
        self.panes[0] = Pane(self, "nvim  prayer.py", 22, 66, 540, 560, ["# prayer.py"], 0)
        self.hole = (round(570 * s), round(700 * s), round(780 * s), round(320 * s))
        self.layer = self.window.create_similar_surface(cairo.Content.COLOR_ALPHA, *self.hole[2:])
        self.stencil, self.dense = None, self.make_dense()
        self.refresh()

    def make_dense(self):
        """Source without indents and line breaks, so the digits have no holes."""
        w, h, line = *self.hole[2:], round(14 * self.s)
        words = " ".join(" ".join(r.split()) for _, rows in self.texts for r in rows if not r.lstrip().startswith("#"))
        self.loop = line * 60
        surface = self.window.create_similar_surface(cairo.Content.COLOR_ALPHA, w, self.loop + h)
        c, width = cairo.Context(surface), int(w / (6.2 * self.s)) + 6
        for i in range((self.loop + h) // line + 1):
            k = i % 60  # start and end match, so it loops without a jump
            ck.text(c, words[k * width:(k + 1) * width], 0, (i + .5) * line, 11.5 * self.s,
                    self.pale if k % 4 == 0 else self.main, 1, weight="Bold")
        return surface

    def refresh(self):
        """Once a second: read the times, redraw source and stencil."""
        now = city_now()
        if self.stamp == (now.hour, now.minute, now.second):
            return
        self.stamp = (now.hour, now.minute, now.second)
        try:
            import data
            self.snap = data.snapshot()
            city = data.CITY
        except Exception as error:  # Without a timetable there is still the clock.
            if self.snap is None:
                print("Prayer times:", error, file=sys.stderr)
            self.snap, city = {"rows": [], "next_label": "", "remaining": None}, "?"
        rows, following, rest = self.snap["rows"], self.snap["next_label"], self.snap["remaining"]
        names = {"Sunrise": "shuruq", "Isha": "isha"}
        key = names.get(following, following.lower())
        left = f"{rest // 3600:02}:{rest % 3600 // 60:02}:{rest % 60:02}" if rest is not None else ""
        at = dict(rows).get(following, f"{now:%H:%M}")
        text = ["from datetime import datetime", "from desert_matrix import azan, screen", "", f'CITY = "{city}"', "TIMES = {"]
        mark = len(text)
        for i, (name, clock) in enumerate(rows):
            word = names.get(name, name.lower())
            if name == following:
                mark = len(text)
            text.append(f'    "{word}":'.ljust(16) + f'"{clock}",' + ("  # <- next" if name == following else ""))
        text += ["}", "", "", "def next_prayer(now):", "    for name, at in TIMES.items():", "        if at > now:",
                 "            return name, at", "", "", "while True:", f'    now = "{now:%H:%M:%S}"', f'    name = "{key}"',
                 f'    left = "{left}"', "    screen.hide(left, inside=code)", "    if not left:", "        azan.play(name)"]
        pane = self.panes[0]
        pane.load(text)
        pane.row, pane.col, pane.mark = len(text) - 1, len(text[-1]), mark if following in dict(rows) else None
        self.cut(following and ("SHURUQ" if following == "Sunrise" else following.upper()), at, left or f"{now:%H:%M:%S}")

    def cut(self, name, at, left):
        w, h = self.hole[2:]
        self.stencil = self.window.create_similar_surface(cairo.Content.ALPHA, w, h)
        c, s = cairo.Context(self.stencil), self.s
        ck.text(c, f"{name}  {at}" if name else "", w / 2, 62 * s, 70 * s, self.pale, 1, .5, weight="ExtraBold")
        ck.text(c, left, w / 2, 196 * s, 150 * s, self.pale, 1, .5, weight="ExtraBold")

    def step(self, dt):
        super().step(dt)
        self.refresh()

    def draw(self, c):
        super().draw(c)
        s, (x, y, w, h) = self.s, self.hole
        # Moving code, visible only where the stencil has digits.
        g = cairo.Context(self.layer)
        g.set_operator(cairo.OPERATOR_CLEAR)
        g.paint()
        g.set_operator(cairo.OPERATOR_OVER)
        g.set_source_rgba(*self.main, .16)
        g.paint()
        g.set_source_surface(self.dense, 0, -round(self.t * 16 * s % self.loop))
        g.paint()
        g.set_operator(cairo.OPERATOR_DEST_IN)
        g.set_source_surface(self.stencil, 0, 0)
        g.paint()
        c.set_source_surface(self.layer, x + (random.randint(-12, 12) if self.logo.left else 0), y)
        c.paint_with_alpha(clamp((self.t - .8) / .8))


# ---------- prayer orbit ----------
class Orbit(Scene):
    """Prayer times as a 24 hour dial: the hand travels to the next prayer."""

    RADIUS, FPS = 315, 18

    def __init__(self, *args):
        super().__init__(*args)
        self.rain, self.logo = Rain(self.art, self.w, self.h, 44, .75), Logo(self.window, self.s * .5, self.palette)
        self.ring, self.when = None, -1.0
        self.snap = {"rows": [], "next_label": "", "remaining": None}
        self.broken = False

    def reset(self):
        super().reset()
        self.rain.reset()
        self.logo.reset()
        self.when = -1.0

    def step(self, dt):
        self.t += dt
        self.rain.step(dt)
        self.logo.step(dt)
        if self.t > self.when:
            self.when = self.t + .5
            try:
                import data
                self.snap = data.snapshot()
            except Exception as error:  # Without a timetable there is still the clock.
                if not self.broken:
                    print("Prayer times:", error, file=sys.stderr)
                self.broken = True

    @staticmethod
    def angle(clock):
        h, m = map(int, clock.split(":")[:2])
        return (h * 60 + m) / 1440 * 2 * math.pi - math.pi / 2

    def make_ring(self):
        s, r = self.s, self.RADIUS * self.s
        size = round(2 * (r + 60 * s))
        surface = self.window.create_similar_surface(cairo.Content.COLOR_ALPHA, size, size)
        c = cairo.Context(surface)
        c.translate(size / 2, size / 2)
        for i in range(144):
            a, long = i / 144 * 2 * math.pi, i % 6 == 0
            c.set_source_rgba(*self.main, .7 if long else .25)
            c.set_line_width(1.6 if long else 1)
            c.move_to(math.cos(a) * (r + 10 * s), math.sin(a) * (r + 10 * s))
            c.line_to(math.cos(a) * (r + (26 if long else 18) * s), math.sin(a) * (r + (26 if long else 18) * s))
            c.stroke()
        for hour in range(0, 24, 3):
            a = hour / 24 * 2 * math.pi - math.pi / 2
            self.text(c, str(hour).translate(DIGITS), math.cos(a) * (r + 43 * s), math.sin(a) * (r + 43 * s), 20,
                      self.sand, 1, .5, font=ck.ARAB)
        c.set_source_rgba(*self.main, .22)
        c.set_line_width(7 * s)
        c.arc(0, 0, r, 0, 7)
        c.stroke()
        return surface, size

    def draw(self, c):
        s, now = self.s, city_now()
        cx, cy, r = self.w / 2, self.h * .5, self.RADIUS * self.s
        self.base(c)
        self.rain.draw(c, clamp(self.t * 2))
        dark = self.art.get("dunkel")
        paint(c, dark, cx - dark[1] / 2, cy - dark[2] / 2, .95)
        rows, following = self.snap["rows"], self.snap["next_label"]
        rest = self.snap["remaining"]
        if self.ring is None:
            self.ring = self.make_ring()
        grow = ease(self.t / 1.1)
        # Rotating eight-point stars
        for i, (size, speed) in enumerate(((.94, .05), (.80, -.08), (.66, .12))):
            c.save()
            c.translate(cx, cy)
            c.rotate(self.t * speed + (1 - grow) * 3)
            c.set_source_rgba(*self.main, (.28 - i * .06) * grow)
            c.set_line_width(1.2)
            half = r * size / math.sqrt(2) * grow
            for turn in (0, math.pi / 4):
                c.save()
                c.rotate(turn)
                c.rectangle(-half, -half, 2 * half, 2 * half)
                c.stroke()
                c.restore()
            c.restore()
        c.set_source_surface(self.ring[0], round(cx - self.ring[1] / 2), round(cy - self.ring[1] / 2))
        c.paint_with_alpha(grow)
        here = self.angle(f"{now:%H:%M}") + now.second / 86400 * 2 * math.pi
        times = dict(rows)
        if following in times:
            names = [n for n, _ in rows]
            before = self.angle(times[names[names.index(following) - 1]])
            target = self.angle(times[following])
            span = (here - before) % (2 * math.pi)
            c.set_line_width(7 * s)
            c.set_source_rgba(*self.main, .95)
            c.arc(cx, cy, r, before, before + span * grow)
            c.stroke()
            # Sparks travel from the hand to the next prayer
            gap = (target - here) % (2 * math.pi)
            for k in range(9):
                p = (self.t * .22 + k / 9) % 1
                a = here + gap * p
                c.set_source_rgba(*self.pale, .8 * math.sin(math.pi * p) * grow)
                c.arc(cx + math.cos(a) * r, cy + math.sin(a) * r, 2.4 * s, 0, 7)
                c.fill()
        for name, at in rows:
            a, hit = self.angle(at), name == following
            pulse = .5 + .5 * math.sin(self.t * 3)
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            if hit:
                glow = cairo.RadialGradient(x, y, 0, x, y, (26 + 14 * pulse) * s)
                glow.add_color_stop_rgba(0, *self.main, .75)
                glow.add_color_stop_rgba(1, *self.main, 0)
                c.set_source(glow)
                c.arc(x, y, 42 * s, 0, 7)
                c.fill()
            c.save()
            c.translate(x, y)
            c.rotate(math.pi / 4 + (self.t if hit else 0))
            half = (8 if hit else 5.5) * s
            c.set_source_rgb(*(self.pale if hit else self.main))
            c.rectangle(-half, -half, 2 * half, 2 * half)
            c.fill()
            c.restore()
        x, y = cx + math.cos(here) * r, cy + math.sin(here) * r
        for size, alpha in ((17, .2), (10, .45), (5, 1)):
            c.set_source_rgba(*self.pale, alpha * grow)
            c.arc(x, y, size * s, 0, 7)
            c.fill()
        # Center: logo, next prayer, time left
        self.logo.draw(c, cx, cy - 122 * s)
        if following:
            wild = self.logo.left > 0
            self.text(c, PRAYERS.get(following, following), cx, cy + 44 * s, 62, self.main, grow, .5, font=ck.ARAB)
            left = f"{rest // 3600:02}:{rest % 3600 // 60:02}:{rest % 60:02}" if rest is not None else "--:--:--"
            ty = cy + 122 * s
            if wild:
                self.text(c, left, cx + random.uniform(-9, 9) * s, ty, 58, self.sand, .6, .5, weight="ExtraBold")
            shown = "".join(random.choice(ck.NOISE) if wild and random.random() > .7 else ch for ch in left)
            self.text(c, shown, cx, ty, 58, self.pale if rest is None or rest > 600 else ck.RED, grow, .5, weight="ExtraBold")
            label = "SHURUQ" if following == "Sunrise" else following.upper()
            self.text(c, ck.scramble(f"UNTIL {label}", self.t - .6), cx, cy + 172 * s, 15, self.sand, 1, .5, spacing=4)
        # Left: clock and date
        x = 118 * s
        self.text(c, ck.scramble(f"{now:%H:%M}", self.t / .9), x, cy - 48 * s, 112, self.pale, 1, 0, weight="ExtraBold")
        self.text(c, f"{now:%S}", x + 356 * s, cy - 22 * s, 38, self.sand)
        self.text(c, ck.scramble(f"{DAYS[now.weekday()]}, {now.day} {MONTHS[now.month - 1]} {now.year}", self.t / 1.1),
                  x + 4 * s, cy + 40 * s, 18, self.main)
        c.set_source_rgba(*self.main, .22)
        c.rectangle(x + 4 * s, cy + 72 * s, 400 * s, 2)
        c.fill()
        c.set_source_rgb(*self.main)
        c.rectangle(x + 4 * s, cy + 72 * s, 400 * s * (now.second + now.microsecond / 1e6) / 60, 2)
        c.fill()
        # Right: all times
        for i, (name, at) in enumerate(rows):
            p = ease((self.t - .3 - i * .09) / .5)
            if p <= 0:
                continue
            hit = name == following
            bx, by, bw, bh = self.w - (470 - 90 * (1 - p)) * s, cy + (i - len(rows) / 2) * 86 * s, 370 * s, 74 * s
            self.box(c, bx, by, bw, bh, (.75 + .25 * math.sin(self.t * 3)) if hit else 0, .8 * p)
            label = "SHURUQ" if name == "Sunrise" else name.upper()
            self.text(c, ck.scramble(label, (self.t - .3 - i * .09) / .7), bx + 20 * s, by + 23 * s, 12, self.sand, p, spacing=2)
            self.text(c, at, bx + 20 * s, by + 49 * s, 25, self.pale if hit else self.main, p, weight="ExtraBold")
            self.text(c, PRAYERS.get(name, ""), bx + bw - 22 * s, by + 36 * s, 35, self.pale if hit else self.main, p, 1,
                      font=ck.ARAB)
        self.beam(c)


SCENES = {"matrix": Matrix, "code": Code, "salah": Salah, "orbit": Orbit}
LABELS = {"matrix": "Matrix Rain", "code": "Code Wall", "salah": "Code + Prayer", "orbit": "Prayer Orbit"}
ADDONS = ck.CONFIG / "scenes"


def addons():
    """Load add-on scenes: every file in ~/.config/desert-matrix/scenes needs a class SCENE.

    Returns {file: error}. A broken file does not affect the others.
    """
    import importlib.util
    broken = {}
    for path in sorted(ADDONS.glob("*.py")):
        try:
            spec = importlib.util.spec_from_file_location(f"dm_scene_{path.stem}", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            if not issubclass(module.SCENE, Scene):
                raise TypeError("SCENE must inherit from scenes.Scene")
            SCENES[path.stem] = module.SCENE
            LABELS[path.stem] = str(getattr(module, "LABEL", path.stem))
        except Exception as error:
            broken[path.name] = f"{type(error).__name__}: {error}"
    return broken
