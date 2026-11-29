"""Independent readout precision and lettering, without changing the timetable."""
import json


def preferences(raw=None):
    raw = raw if isinstance(raw, dict) else {}
    result = {}
    for key in ('clock', 'left'):
        defaults = dict(seconds=key == 'left', scale=100, gap=0, hm=True, ms=True, fill='inherit', heading='both')
        obj = raw.get(key)
        if isinstance(obj, dict):
            for field, val in obj.items():
                if (field in ('seconds', 'hm', 'ms') and type(val) is bool
                        or field == 'scale' and type(val) is int and 25 <= val <= 125
                        or field == 'gap' and type(val) is int and 0 <= val <= 15
                        or field == 'fill' and val in ('inherit', 'plain', 'micro')
                        or field == 'heading' and val in ('both','interface','arabic','latin','learn','none')):
                    defaults[field] = val
        result[key] = defaults
    return result


def read(path, fallback=None):
    try:
        return preferences(json.loads(path.read_text()))
    except (OSError, ValueError):
        return preferences(fallback)


def value(text, prefs, quiet=False):
    if text.count(':') == 2 and (quiet or not prefs['seconds']):
        return text.rsplit(':', 1)[0]
    return text


def heading(key, mode, interface):
    arabic, latin = ('الْوَقْت','al-waqt') if key == 'clock' else ('الْمُتَبَقِّي','al-mutabaqqī')
    return {'both':(interface,arabic),'interface':(interface,''),'arabic':('',arabic),
            'latin':(latin,''),'learn':(latin,arabic),'none':('','')}.get(mode,(interface,arabic))


def segments(text, prefs):
    """Text, relative font size and visibility; hidden marks retain space."""
    groups = text.split(':')
    if len(groups) not in (2, 3):
        return [(text, 100, True)]
    result = []
    for i, group in enumerate(groups):
        size = prefs['scale'] if i == 2 else 100
        if i:
            result.append((':', size, prefs['hm' if i == 1 else 'ms']))
        result.append((group, size, True))
    return result


def runs(template, text, prefs):
    """Build LTR, baseline-aligned shaped runs with reserved separator space."""
    from gi.repository import Pango
    basefont = template.get_font_description()
    baseline = template.get_baseline() / Pango.SCALE
    pad = basefont.get_size() / Pango.SCALE * prefs['gap'] / 100
    cursor, output = 0, []
    for item, size, show in segments(text, prefs):
        lay = template.copy()
        font = basefont.copy()
        font.set_absolute_size(basefont.get_size() * size / 100)
        lay.set_font_description(font)
        lay.set_text(item, -1)
        ink, logical = lay.get_pixel_extents()
        if item == ':':
            cursor += pad
        if show:
            output.append((lay, cursor, baseline - lay.get_baseline()/Pango.SCALE))
        cursor += logical.width
        if item == ':':
            cursor += pad
    return output, cursor
