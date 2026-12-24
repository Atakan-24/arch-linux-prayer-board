"""Animations for switching workspace, background or idle screen.

Every style covers the screen at once and then reveals the new picture.
draw(c, p) gets the progress p from 0 to 1.
"""
import math
import random

from scenes import SOURCES, cairo, ck, clamp, ease, paint


class Style:
    LENGTH = .8

    def __init__(self, art, width, height, text, direction):
        self.art, self.w, self.h, self.text, self.side = art, width, height, text, direction
        self.s = art.scale
        self.main, self.pale, self.sand = ck.PALETTES[art.palette]
        self.setup()

    def setup(self):
        pass

    def dark(self, c, alpha=1.0):
        c.set_source_rgba(*(v * .02 for v in self.main), alpha)

    def number(self, c, alpha=1.0, dx=0, wild=False):
        """The large numeral in the center, optionally torn into strips."""
        sprite = self.art.glyph(self.text, 520)
        _, gw, gh = sprite
        x, y = (self.w - gw) / 2 + dx, (self.h - gh) / 2
        if not wild:
            paint(c, sprite, x, y, alpha)
            return
        strips = 18
        for i in range(strips):
            jump = random.uniform(-70, 70) * self.s if random.random() > .55 else 0
            c.save()
            c.rectangle(0, round(y + i * gh / strips), self.w, math.ceil(gh / strips))
            c.clip()
            paint(c, sprite, x - jump * 1.6, y, .3 * alpha)
            paint(c, sprite, x + jump, y, alpha)
            c.restore()


class Glitch(Style):
    """Glitch: torn numeral with rain."""

    LENGTH = .62

    def setup(self):
        self.columns = [(random.random() * self.w, random.uniform(-.55, .25), self.art.get(f"regen{random.randrange(10)}"),
                         random.uniform(.5, 1)) for _ in range(26)]

    def draw(self, c, p):
        out = 1 - clamp((p - .55) / .45)
        self.dark(c, .62 * out)
        c.paint()
        for x, offset, sprite, alpha in self.columns:
            paint(c, sprite, x, (offset + p * 1.5) * self.h, alpha * out)
        dx = self.side * (1 - ease(p / .35)) * self.w * .22
        self.number(c, out * clamp(p / .1), dx, p < .3 or p > .72)
        c.set_source_rgba(*self.pale, .8 * out)
        c.rectangle(0, self.h * ease(p), self.w, 2)
        c.fill()


class Rain(Style):
    """A curtain of digit rain that falls column by column."""

    LENGTH = 1.0

    def setup(self):
        self.step = 38 * self.s
        self.drops = []
        for i in range(math.ceil(self.w / self.step)):
            wave = abs(i * self.step / self.w - (0 if self.side > 0 else 1)) * .22
            self.drops.append((i * self.step, .12 + wave + random.random() * .2, self.art.get(f"regen{random.randrange(10)}"),
                               random.uniform(.55, 1)))

    def draw(self, c, p):
        for x, delay, sprite, alpha in self.drops:
            q = clamp((p - delay) / .5)
            y = self.h * 1.15 * q * q
            if y < self.h:
                self.dark(c)
                c.rectangle(x, y, math.ceil(self.step), self.h - y)
                c.fill()
                c.set_source_rgba(*self.pale, .9 * clamp(q * 8))
                c.rectangle(x + 6 * self.s, y, self.step - 12 * self.s, 2)
                c.fill()
            paint(c, sprite, x, y - sprite[2] * .8, alpha * (1 - clamp((p - .8) / .2)))
        self.number(c, clamp(p / .08) * (1 - clamp((p - .3) / .3)), wild=p > .3)


class Arch(Style):
    """The Arch logo assembles, then tears the screen into 23 strips."""

    LENGTH = 1.05

    def setup(self):
        self.off = [random.uniform(-500, 500) * self.s for _ in range(23)]
        self.late = [random.random() * .12 for _ in range(23)]

    def draw(self, c, p):
        s, band, rows = self.s, 20 * self.s, 23
        top = self.h / 2 - 11.5 * band - 30 * s
        for i in range(rows):
            gone = clamp((p - .5 - self.late[i]) / .38)
            slide = (1 if i % 2 else -1) * gone * gone * self.w * 1.1
            y0 = 0 if i == 0 else round(top + i * band)
            y1 = self.h if i == rows - 1 else round(top + (i + 1) * band)
            self.dark(c)
            c.rectangle(slide, y0, self.w, y1 - y0)
            c.fill()
            if gone:
                c.set_source_rgba(*self.main, .8 * (1 - gone))
                c.rectangle(slide, y1 - 1, self.w, 1)
                c.fill()
            row = self.art.get(f"logo{i}")
            come = self.off[i] * (1 - ease(p / .28))
            if (.28 < p < .36 or .44 < p < .52) and random.random() > .5:
                come += random.uniform(-80, 80) * s
                paint(c, row, (self.w - row[1]) / 2 - come + slide, top + i * band, .3)
            paint(c, row, (self.w - row[1]) / 2 + come + slide, top + i * band, clamp(p / .12))
        flash = self.art.get("blitz")
        paint(c, flash, (self.w - flash[1]) / 2, top, clamp(1 - abs(p - .3) / .08) * .8)
        note = ck.scramble(f"[ {self.text} ]", p / .35)
        ck.text(c, note, self.w / 2, top + 23 * band + 44 * s, 40 * s, self.main, 1 - clamp((p - .5) / .15), .5, font=ck.ARAB)


class Code(Style):
    """A screen full of code whose lines vanish one by one."""

    LENGTH = 1.0
    LINE = 30

    def setup(self):
        self.line = round(self.LINE * self.s)
        self.count = math.ceil(self.h / self.line)
        if "transition-code" not in self.art.cache:
            lines = []
            for _, path in SOURCES:
                try:
                    lines += [r[:150] for r in path.read_text().splitlines() if len(r.strip()) > 24]
                except OSError:
                    continue
            lines = lines or ["while True: pass"]
            surface = self.art.window.create_similar_surface(cairo.Content.COLOR_ALPHA, self.w, self.line * 90)
            c = cairo.Context(surface)
            for i in range(90):
                ck.text(c, random.choice(lines), 24 * self.s, (i + .5) * self.line, 17 * self.s,
                        self.pale if i % 9 == 0 else self.main, random.uniform(.35, 1), weight="Medium")
            self.art.cache["transition-code"] = (surface, self.w, self.line * 90)
        self.start = random.randrange(90 - self.count) if self.count < 90 else 0
        order = list(range(self.count))
        random.shuffle(order)
        self.order = [n / self.count for n in order]

    def draw(self, c, p):
        surface = self.art.cache["transition-code"][0]
        for i, order in enumerate(self.order):
            gone = clamp((p - .3 - order * .42) / .2)
            if gone >= 1:
                continue
            y, tall = i * self.line, self.line * (1 - gone)
            self.dark(c)
            c.rectangle(0, y + (self.line - tall) / 2, self.w, math.ceil(tall))
            c.fill()
            if gone:
                c.set_source_rgba(*self.pale, 1 - gone)
                c.rectangle(self.w * gone * (1 if i % 2 else 0), y + self.line / 2, self.w * (1 - gone), 2)
                c.fill()
                continue
            c.save()
            c.rectangle(0, y, self.w * clamp(p * 7 - order), self.line)
            c.clip()
            c.set_source_surface(surface, 0, y - (self.start + i) * self.line)
            c.paint()
            c.restore()
        self.number(c, clamp(p / .1) * (1 - clamp((p - .5) / .25)), wild=p > .5)


class Tiles(Style):
    """Digit tiles that flip over in a wave."""

    LENGTH = .9

    def setup(self):
        self.nx, self.ny = 16, 9
        self.faces = [[(self.art.glyph(str(random.randrange(10)).translate(ck.DIGITS), 74), random.uniform(.15, .7))
                       for _ in range(self.nx)] for _ in range(self.ny)]

    def draw(self, c, p):
        tw, th = self.w / self.nx, self.h / self.ny
        for y in range(self.ny):
            for x in range(self.nx):
                far = (x if self.side > 0 else self.nx - 1 - x) / self.nx * .7 + y / self.ny * .3
                q = clamp((p - .18 - far * .5) / .3)
                if q >= 1:
                    continue
                half = tw / 2 * math.cos(q * math.pi / 2)
                cx, top = (x + .5) * tw, y * th
                self.dark(c)
                c.rectangle(cx - half, top, 2 * half + 1, th + 1)
                c.fill_preserve()
                c.set_source_rgba(*self.main, .10 + .8 * math.sin(q * math.pi))
                c.set_line_width(1)
                c.stroke()
                face, alpha = self.faces[y][x]
                if q < .5:
                    paint(c, face, cx - face[1] / 2, top + (th - face[2]) / 2, alpha * (1 - 2 * q))
        self.number(c, clamp(p / .1) * (1 - clamp((p - .32) / .25)), wild=p > .36)


class Gate(Style):
    """Two slanted gates slide apart and split the numeral."""

    LENGTH = .85

    def draw(self, c, p):
        slant, move = 130 * self.s, ease((p - .3) / .62) * (self.w / 2 + 160 * self.s)
        shake = random.uniform(-4, 4) * self.s if .2 < p < .34 else 0
        for side in (-1, 1):
            c.save()
            c.translate(side * move + shake, 0)
            mid = self.w / 2
            c.move_to(mid + slant, 0)
            c.line_to(mid - slant, self.h)
            c.line_to(mid - slant if side < 0 else self.w + slant, self.h)
            edge = -slant if side < 0 else self.w + slant
            c.line_to(edge, self.h)
            c.line_to(edge, 0)
            c.close_path()
            path = c.copy_path()
            self.dark(c)
            c.fill()
            c.append_path(path)
            c.clip()
            for i in range(14):
                c.set_source_rgba(*self.main, .05 + .03 * (i % 3))
                c.rectangle(mid + side * (90 + i * 68) * self.s, 0, 2, self.h)
                c.fill()
            self.number(c, clamp(p / .1), wild=.22 < p < .34)
            c.restore()
            c.save()
            c.translate(side * move + shake, 0)
            for width, alpha in ((14, .12), (6, .3), (2, 1)):
                c.set_source_rgba(*(self.pale if width == 2 else self.main), alpha * clamp(p / .15))
                c.set_line_width(width * self.s)
                c.move_to(mid + slant, 0)
                c.line_to(mid - slant, self.h)
                c.stroke()
            c.restore()


STYLES = {"arch": Arch, "rain": Rain, "code": Code, "gate": Gate, "tiles": Tiles, "glitch": Glitch}
LABELS = {"arch": "Arch Tear", "rain": "Rain", "code": "Code", "gate": "Gate", "tiles": "Tiles", "glitch": "Glitch",
          "shuffle": "Shuffle"}


def make(name, *args):
    return (STYLES.get(name) or random.choice(list(STYLES.values())))(*args)
