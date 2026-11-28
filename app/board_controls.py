"""Countdown learning card and independent rain/logo appearance controls."""
from ui_language import tr
from copy import deepcopy

BOUNDARIES = ('zero', 'ten', 'alternate')
# Earlier showcase default and the current device snapshot, respectively.
BUILTINS = {'Earlier': ([3,64,5,18,36,50,50,82,1,'#ffe3a3',20], True, 24),
            'Current': ([2,36,1,31,50,72,25,100,0,'#b77100',13], True, 18)}


IDLE_MINUTES = (0, 1, 2, 5, 10, 15, 30, 60)


def idle_state(settings, elapsed):
    def due(name):
        value = settings.get(name, 0)
        return type(value) is int and value in IDLE_MINUTES and value > 0 and elapsed >= value * 60
    return due('quiet'), due('dim')


def card_index(seconds, mode='zero'):
    seconds = max(0, seconds)
    digit = seconds % 10
    if seconds and not digit and (mode == 'ten' or (mode == 'alternate' and seconds // 10 % 2)):
        return 10
    return digit


def logo_color(color, brightness):
    return '#' + ''.join(f'{min(255, max(0, round(int(color[i:i+2],16)*brightness/100))):02x}' for i in (1,3,5))


def rain_preset(fx, name):
    if name not in BUILTINS:
        return deepcopy(fx['rain_presets'][name])
    values, edge, fps = BUILTINS[name]
    return dict(regen=list(values), rain_edge=edge, rain_fps=fps)


def save_rain(fx, name):
    name = name.strip()
    if not name or name.casefold() in {n.casefold() for n in BUILTINS}:
        raise ValueError('Use a name other than Earlier or Current.')
    fx.setdefault('rain_presets', {})[name] = dict(regen=list(fx['regen']), rain_edge=fx.get('rain_edge',True), rain_fps=fx.get('rain_fps',24))


def add_rain_controls(Gtk, Gdk, parent, fx, widgets, edge, fps, persist):
    picker = Gtk.ComboBoxText.new_with_entry()
    picker.get_child().get_accessible().set_name(tr('Rain preset name'))
    def refresh(name):
        picker.remove_all()
        for key in (*BUILTINS, *sorted(fx.get('rain_presets', {}))):
            picker.append(key, tr(key) if key in BUILTINS else key)
        picker.get_child().set_text(tr(name) if name in BUILTINS else name)
    def load(name):
        try: patch = rain_preset(fx, name)
        except KeyError:
            message.set_text(tr('Select a saved preset first.')); return
        for i, (widget, value) in enumerate(zip(widgets, patch['regen'])):
            if i in (0,8): widget.set_active(value)
            elif i == 9:
                rgba = Gdk.RGBA(); rgba.parse(value); widget.set_rgba(rgba)
            else: widget.set_value(value)
        edge.set_active(patch['rain_edge']); fps.set_value(patch['rain_fps'])
        fx.update(patch); persist(); refresh(name); message.set_text(tr('Loaded: ') + (tr(name) if name in BUILTINS else name))
    def save(*_):
        name = picker.get_child().get_text().strip()
        try: save_rain(fx, name)
        except ValueError as exc: message.set_text(tr(str(exc))); return
        persist(); refresh(name); message.set_text(tr('Saved: ') + name)
    parent.pack_start(picker,False,False,0); refresh(''); row=Gtk.Box(spacing=5); parent.pack_start(row,False,False,0)
    for title, action in [('Load',lambda *_:load(picker.get_active_id() or picker.get_child().get_text().strip())),('Save named preset',save),('Reset to current',lambda *_:load('Current'))]:
        button=Gtk.Button(label=tr(title)); button.connect('clicked',action); row.pack_start(button,True,True,0)
    message=Gtk.Label(); parent.pack_start(message,False,False,0)
