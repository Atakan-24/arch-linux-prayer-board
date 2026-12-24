"""Draws the lock screen and a login background. Usage: lock_image.py OUT.png [login] [WxH]"""
import random
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path.home() / ".local/share/desert-matrix/prayer")]
import cockpit as ck  # noqa: E402
from cockpit import GOLD, PALE, SAND, cairo  # noqa: E402

OWNER = ck.owner()


def sprite(name):
    image = cairo.ImageSurface.create_from_png(str(ck.ART / f"{name}.png"))
    return image if name == "dunkel" else ck.tint(image)


def render(target, login=False, size=(1920, 1080)):
    w, h = size
    s = min(w / 1920, h / 1080)
    image = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    c = cairo.Context(image)
    shade = cairo.LinearGradient(0, 0, 0, h)
    shade.add_color_stop_rgb(0, .035, .026, .016)
    shade.add_color_stop_rgb(1, 0, 0, 0)
    c.set_source(shade)
    c.paint()
    random.seed()
    drops = [sprite(f"regen{i}") for i in range(10)]
    for x in range(0, w, 38):
        for _ in range(2):
            drop = random.choice(drops)
            c.set_source_surface(drop, x + random.randrange(14), random.randrange(-300, h))
            c.paint_with_alpha(random.uniform(.10, .55))
    c.translate(w / 2, 0)
    c.scale(s, s)
    dark = sprite("dunkel")
    c.set_source_surface(dark, -550, 0)
    c.paint()
    c.set_source_surface(dark, -550, 0)
    c.paint_with_alpha(.6)

    def logo(cx, cy, scale):
        c.save()
        c.translate(cx, cy)
        c.scale(scale, scale)
        c.set_source_surface(sprite("schein"), -290, -290)
        c.paint()
        for i in range(23):
            c.set_source_surface(sprite(f"logo{i}"), -230, -230 + i * 20)
            c.paint()
        c.restore()

    if login:
        logo(0, 205, .62)
        ck.text(c, "DESERT MATRIX", 0, 382, 34, GOLD, 1, .5, spacing=12, weight="ExtraBold")
        ck.text(c, f"ARCH LINUX  //  {OWNER}", 0, 424, 13, SAND, 1, .5, spacing=4)
    else:
        logo(0, 190, .55)
        ck.text(c, f"LOCKED  //  {OWNER}", 0, 640, 15, SAND, 1, .5, spacing=5)
        ck.panel(c, -230, 690, 460, 64, 16, .35, (.03, .021, .012, .9))
        ck.text(c, ">", -206, 722, 24, SAND)
        ck.text(c, "Type password, press Enter", -172, 722, 16, SAND)
        try:
            import data
            snap = data.snapshot()
            rows, following = snap["rows"], snap["next_label"]
        except Exception:  # Locking must never fail because of the timetable.
            rows, following = [], ""
        step = 128
        for i, (name, at) in enumerate(rows):
            x = (i - (len(rows) - 1) / 2) * step
            ck.panel(c, x - 58, 880, 116, 74, 12, 1 if name == following else .1)
            title = "SHURUQ" if name == "Sunrise" else name.upper()
            ck.text(c, title, x, 901, 11, PALE if name == following else SAND, 1, .5, spacing=1.5)
            ck.text(c, at, x, 929, 22, PALE if name == following else GOLD, 1, .5)
    image.write_to_png(str(target))


if __name__ == "__main__":
    extra = sys.argv[2:]
    wanted = next((a for a in extra if a[0].isdigit()), "1920x1080")
    render(sys.argv[1], "login" in extra, tuple(map(int, wanted.split("x"))))
