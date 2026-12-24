"""Color themes for the whole desktop. No GTK here, so terminal and MCP can use it too.

Your own themes: ~/.config/desert-matrix/palettes.json
{"ocean": {"label": "Ocean", "colors": ["#4fd1c5", "#e6fffa", "#2c7a7b"]}}
Order of colors: main, bright, dim.
"""
import colorsys
import json
import re
from pathlib import Path

CONFIG = Path.home() / ".config/desert-matrix"
BUILTIN = {"gold": ("Desert Gold", ((.945, .812, .596), (1, .95, .84), (.72, .53, .30))),
           "green": ("Matrix Green", ((.42, .93, .53), (.86, 1, .89), (.20, .56, .30))),
           "blue": ("Arch Blue", ((.33, .74, .98), (.87, .96, 1), (.15, .45, .70))),
           "red": ("Blood Red", ((1, .42, .38), (1, .90, .87), (.66, .22, .20))),
           "neon": ("Neon Violet", ((.80, .55, 1), (.96, .91, 1), (.48, .29, .72)))}


def parse(value):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f"Not a #rrggbb color: {value!r}")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def themes():
    """All themes: {name: (label, (main, bright, dim))}. Broken entries are skipped."""
    found = dict(BUILTIN)
    try:
        own = json.loads((CONFIG / "palettes.json").read_text())
    except (OSError, ValueError):
        return found
    for name, entry in own.items() if isinstance(own, dict) else ():
        try:
            colors = tuple(parse(c) for c in entry["colors"])
            if len(colors) == 3 and name not in BUILTIN:
                found[name] = (str(entry.get("label") or name), colors)
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return found


def current():
    try:
        name = json.loads((CONFIG / "scene.json").read_text()).get("color")
    except (OSError, ValueError, AttributeError):
        name = None
    return name if name in themes() else "gold"


def recolor(css, name):
    """Turn the gold tones of a stylesheet into the theme. Red and gray stay."""
    if name == "gold":
        return css
    main = themes()[name][1][0]
    hue, _, strong = colorsys.rgb_to_hls(*main)

    def swap(match):
        h, light, s = colorsys.rgb_to_hls(*parse(match[0]))
        if s < .08 or not .04 < h < .17:
            return match[0]
        return "#" + "".join(f"{round(v * 255):02x}" for v in colorsys.hls_to_rgb(hue, light, min(s, strong)))
    return re.sub(r"#[0-9a-fA-F]{6}", swap, css.decode()).encode()
