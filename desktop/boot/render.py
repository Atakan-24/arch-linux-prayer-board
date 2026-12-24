"""Renders the images of the desert-matrix Plymouth theme (designed at 1920x1080)."""
import random
from pathlib import Path

import cairo
import gi

gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GdkPixbuf, Pango, PangoCairo

OUT = Path(__file__).with_name("theme")
random.seed(1447)
ARAB = "٠١٢٣٤٥٦٧٨٩"
RAIN = ARAB * 3 + "0123456789" + "ابتثجحخدذرزسشصضطظعغفقكلمنهوي"
GOLD, SAND, PALE = (.945, .812, .596), (.72, .53, .30), (1, .95, .84)
SIZE, SLICES = 460, 23


def surface(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(w), int(h))
    return s, cairo.Context(s)


def text(c, t, x, y, px, color, alpha=1, font="Amiri Bold", center=True, spacing=0):
    lay = PangoCairo.create_layout(c)
    d = Pango.FontDescription(font)
    d.set_absolute_size(px * Pango.SCALE)
    lay.set_font_description(d)
    if spacing:
        a = Pango.AttrList()
        a.insert(Pango.attr_letter_spacing_new(int(spacing * Pango.SCALE)))
        lay.set_attributes(a)
    lay.set_text(t, -1)
    w, h = lay.get_pixel_size()
    c.move_to(x - (w / 2 if center else 0), y - (h / 2 if center else 0))
    c.set_source_rgba(*color, alpha)
    PangoCairo.show_layout(c, lay)
    return w, h


# Rain: strips with a bright head and a fading tail
for n in range(10):
    size = (17, 21, 26)[n % 3]
    length = random.randint(13, 22)
    s, c = surface(size + 8, length * size * 1.05 + size)
    for i in range(length):
        p = i / (length - 1)
        y = i * size * 1.05 + size * .8
        head = i == length - 1
        if head:
            g = cairo.RadialGradient(size / 2 + 4, y, 0, size / 2 + 4, y, size / 2 + 4)
            g.add_color_stop_rgba(0, *GOLD, .45)
            g.add_color_stop_rgba(1, *GOLD, 0)
            c.set_source(g)
            c.paint()
        color = PALE if head else tuple(a + (b - a) * p for a, b in zip(SAND, GOLD))
        text(c, random.choice(RAIN), size / 2 + 4, y, size, color, 1 if head else .08 + .8 * p ** 1.8)
    s.write_to_png(str(OUT / f"regen{n}.png"))

# Logo as a mask
pix = GdkPixbuf.Pixbuf.new_from_file_at_size("/usr/share/pixmaps/archlinux-logo.svg", SIZE, SIZE)
W, H = pix.get_width(), pix.get_height()
mask, c = surface(SIZE, SIZE)
Gdk.cairo_set_source_pixbuf(c, pix, (SIZE - W) / 2, (SIZE - H) / 2)
c.paint()

# Logo made of digits, cut into rows
digits, c = surface(SIZE, SIZE)
step = SIZE / 46
for row in range(46):
    for col in range(50):
        text(c, random.choice(ARAB if row % 2 else ARAB + "01"), (col + .5) * SIZE / 50, (row + .5) * step,
             13, tuple(a + (b - a) * random.random() for a, b in zip(GOLD, PALE)),
             random.uniform(.55, 1), "Amiri Bold" if row % 2 else "JetBrains Mono Bold")
c.set_operator(cairo.OPERATOR_DEST_IN)
c.set_source_surface(mask)
c.paint()
cut = SIZE // SLICES
for n in range(SLICES):
    s, c = surface(SIZE, cut)
    c.set_source_surface(digits, 0, -n * cut)
    c.paint()
    s.write_to_png(str(OUT / f"logo{n}.png"))

# Glow behind the logo: a blurred gold copy
small, c = surface(SIZE // 10 + 12, SIZE // 10 + 12)
c.translate(6, 6)
c.scale(.1, .1)
c.set_source_rgb(*GOLD)
c.mask_surface(mask)
glow, c = surface(SIZE + 120, SIZE + 120)
for dx in range(-24, 25, 8):
    for dy in range(-24, 25, 8):
        c.save()
        c.translate(dx, dy)
        c.scale(10, 10)
        c.set_source_surface(small)
        c.get_source().set_filter(cairo.FILTER_BILINEAR)
        c.paint_with_alpha(.02)
        c.restore()
glow.write_to_png(str(OUT / "schein.png"))
flash, c = surface(SIZE, SIZE)
c.set_source_rgb(*PALE)
c.mask_surface(mask)
flash.write_to_png(str(OUT / "blitz.png"))

# Dark center, so logo and text stay readable
s, c = surface(1100, 1000)
c.scale(1, 1000 / 1100)
g = cairo.RadialGradient(550, 550, 60, 550, 550, 550)
for p, a in ((0, .93), (.45, .82), (.75, .4), (1, 0)):
    g.add_color_stop_rgba(p, .012, .009, .006, a)
c.set_source(g)
c.paint()
s.write_to_png(str(OUT / "dunkel.png"))


def words(name, t, px, color, spacing, font="JetBrains Mono ExtraBold"):
    probe, c = surface(10, 10)
    w, h = text(c, t, 0, 0, px, color, 1, font, False, spacing)
    s, c = surface(w + 8, h + 4)
    text(c, t, 4, 2, px, color, 1, font, False, spacing)
    s.write_to_png(str(OUT / f"{name}.png"))


for i, ch in enumerate("DESERT MATRIX"):
    if ch != " ":
        words(f"titel{i}", ch, 52, GOLD, 0)
for i in range(6):
    words(f"wirr{i}", "#%&@$?"[i], 52, SAND, 0)
words("start", "ARCH LINUX  //  BTW", 19, SAND, 5, "JetBrains Mono Bold")
words("off", "SYSTEM OFFLINE  //  مع السلامة", 19, SAND, 5, "JetBrains Mono Bold")
words("neu", "RESTARTING  //  BRB", 19, SAND, 5, "JetBrains Mono Bold")

s, c = surface(620, 4)
c.set_source_rgba(*SAND, .28)
c.paint()
s.write_to_png(str(OUT / "leiste.png"))
s, c = surface(620, 4)
g = cairo.LinearGradient(0, 0, 620, 0)
g.add_color_stop_rgb(0, *SAND)
g.add_color_stop_rgb(1, *PALE)
c.set_source(g)
c.paint()
s.write_to_png(str(OUT / "balken.png"))
s, c = surface(60, 60)
g = cairo.RadialGradient(30, 30, 0, 30, 30, 30)
g.add_color_stop_rgba(0, 1, 1, 1, 1)
g.add_color_stop_rgba(.15, *PALE, .8)
g.add_color_stop_rgba(1, *GOLD, 0)
c.set_source(g)
c.paint()
s.write_to_png(str(OUT / "funke.png"))
s, c = surface(1920, 90)
g = cairo.LinearGradient(0, 0, 0, 90)
g.add_color_stop_rgba(0, *GOLD, 0)
g.add_color_stop_rgba(.96, *GOLD, .10)
g.add_color_stop_rgba(1, *PALE, .5)
c.set_source(g)
c.paint()
s.write_to_png(str(OUT / "strahl.png"))

# Calm ground below the boot log
s, c = surface(620, 330)
c.scale(1, .5)
g = cairo.RadialGradient(120, 460, 40, 120, 460, 480)
for p, a in ((0, .94), (.55, .8), (1, 0)):
    g.add_color_stop_rgba(p, .012, .009, .006, a)
c.set_source(g)
c.paint()
s.write_to_png(str(OUT / "konsole.png"))
