"""Public appearance baseline, independent of personal data and integrations."""
import json

from tempfile import NamedTemporaryFile
from pathlib import Path
from board_readout import preferences

GROUPS = ('Local time', 'Time left', 'Prayer times', 'Prayer names', 'Header', 'Headings', 'Number cards')
MARKER = 'appearance-profile.json'
PALETTE = {'Background':'#000000','Prayer times':'#d1ac8a','Prayer names':'#d8b697','Next prayer time':'#e8c194','Local time':'#dbb796','Time left':'#f1cf98','Header':'#d5b596','Hijri date':'#ebc39b','Headings':'#dabb9e','Number cards':'#f3dfbd','Dividers':'#594533','Sun icon':'#eeb874'}


def section(color='#ffe3a3', fill=0, step=8):
    return [fill,100,step,100,0,0,color]


def defaults(kind='current'):
    """Return independent values; legacy fallback reproduces v0.5.0 defaults."""
    pal = PALETTE.copy()
    opts = [0,4,0]
    if kind == 'legacy':
        pal['Number cards'] = '#deb58c'
        fx = dict(bewegung=0,tempo=3,regen=[3,64,5,18,36,50,50,82,1,'#ffe3a3',20],eigenfarbe={},bereiche={g:section() for g in GROUPS})
        art = [3,1030,520,850,32,0,4800,'#ffe3a3']
        read = preferences()
    else:
        fx = dict(bewegung=6,tempo=3,regen=[2,36,1,31,50,72,25,100,0,'#b77100',13],
                  rain_edge=True,rain_fps=18,terminal_logo=True,logo_pulse=False,animate_art=True,
                  wave_period=12,wave_speed=30,wave_width=60,wave_contrast=35,bounce=False,bounce_size=54,bounce_speed=300,
                  logo_brightness=100,striche=35,system=0,board_scope='plain',prayer_accents=False,name_language=1,
                  next_color='#e8c194',urgent_red='#710303',second_card=0,card_texture=2,card_below=False,
                  card_boundary='ten',elements={},left_auto={},fixed_ink={},keep_arabic={},
                  # Public row positions, not a snapshot of private per-element overrides.
                  next_fill={f'prayer-time:{i}':0 for i in range(1,8)},
                  eigenfarbe={g: g in ('Local time','Time left','Headings','Number cards') for g in GROUPS},
                  bereiche={'Local time':section('#ffffff'),'Time left':section('#f1cf98',3),
                            'Prayer times':section('#ffe3a3',3,5),'Prayer names':section(), 'Header':section(),
                            'Headings':section('#dabb9e'),'Number cards':section('#f3dfbd')})
        art = [3,1050,533,1010,100,1,4050,'#d8b786']
        # The public heading choices are static; the personal hour/current-prayer headings are not shipped.
        read = preferences({'clock':{'fill':'micro','heading':'latin','ms':False},
                            'left':{'fill':'plain','heading':'learn'}})
    return {'farben.json':pal,'kunst.json':fx,'arch-art.json':art,'anzeige.json':opts,'readouts.json':read}


def profile(directory):
    """Choose once: preserve older explicit and implicit settings on upgrades."""
    marker = directory / MARKER
    try:
        existing = json.loads(marker.read_text())
        if existing in ('legacy','current'): return existing
    except (OSError, ValueError):
        pass
    clues = (*defaults().keys(), 'spiegel.json', 'named-styles.json', 'stil-wueste.json')
    kind = 'legacy' if any((directory / name).exists() for name in clues) else 'current'
    write(marker, kind)
    return kind


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile('w', dir=path.parent, delete=False) as tmp:
        json.dump(value, tmp)
    Path(tmp.name).replace(path)


def reset(directory):
    """Overwrite active visual fields only; don't delete presets or unknown settings."""
    values = defaults()
    path = directory / 'kunst.json'
    try:
        existing = json.loads(path.read_text())
        if isinstance(existing, dict):
            # All non-appearance keys, including named rain presets and CPU policy, survive.
            kept = {k: v for k, v in existing.items() if k not in values['kunst.json']}
            values['kunst.json'].update(kept)
    except (OSError, ValueError):
        pass
    for name, value in values.items(): write(directory / name, value)
    write(directory / MARKER, 'current')
