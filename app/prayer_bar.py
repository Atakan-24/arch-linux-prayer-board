"""Compact prayer timetable, independent of the full board's rendering loop."""
from pathlib import Path
import os
import sys
import subprocess
from board_platform import backend, configure
from ui_language import prayer_name, tr, watch_preference


def caption(snap):
    if snap.get('next_label') and snap.get('next_time'):
        return f"{prayer_name(snap['next_label'])} · {snap['next_time']}"
    return tr('No next prayer confirmed' if snap.get('rows') else 'Prayer times unavailable')


def bar_lines(snap, layout, show_clock=False):
    lines = [('time', caption(snap))]
    seconds = snap.get('remaining')
    if isinstance(seconds, int) and seconds >= 0 and layout != 'hidden':
        hours, rest = divmod(seconds, 3600)
        minutes, seconds = divmod(rest, 60)
        lines.insert(0 if layout == 'above' else 1, ('countdown', f'{hours:02}:{minutes:02}:{seconds:02}'))
    clock = snap.get('clock')
    if show_clock and isinstance(clock,str) and len(clock)>=5:
        lines.insert(0, ('clock',clock[:5]))
    return lines


def timetable(snap):
    return '\n'.join(f'{prayer_name(name)}   {tm}' for name, tm in snap.get('rows', [])) or tr('No confirmed timetable')


def panel(snap, fmt):
    import json
    if fmt == 'waybar':
        return json.dumps({'text': caption(snap), 'tooltip': timetable(snap)}, ensure_ascii=False)
    return caption(snap)


DEFAULTS = dict(edge='top', monitor=-1, x=6, y=6, layout='below', time='#ffffff', countdown='#ffc857', box='#243040', clock='#d8e9f8', show_clock=False, size=100)
EDGES = ('top', 'bottom', 'left', 'right', 'free')
LAYOUTS = ('below', 'above', 'hidden')


def settings(path):
    import json, re
    prefs = DEFAULTS.copy()
    try:
        raw = json.loads(path.read_text())
    except (OSError, ValueError):
        raw = {}
        try:
            if path.with_name('bar-position').read_text().strip() == 'left':
                prefs['edge'] = 'free'
        except OSError:
            pass
    if isinstance(raw, dict):
        for k, v in raw.items():
            if ((k == 'edge' and v in EDGES) or (k == 'layout' and v in LAYOUTS)
                    or (k in ('time','countdown','box','clock') and isinstance(v,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',v))
                    or (k=='show_clock' and type(v) is bool) or (k=='size' and type(v) is int and 65<=v<=150)
                    or (k in ('monitor','x','y') and type(v) is int and (-1 if k=='monitor' else 0) <= v <= 65535)):
                prefs[k] = v
    return prefs


def run(source):
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk, GLib
    app = Gtk.Application(application_id='io.github.archprayerboard.Bar')

    def activate(app):
        if app.get_active_window():
            return
        win = Gtk.ApplicationWindow(application=app, title=tr('Prayer time bar'))
        mode, layer = backend(win.get_display())
        configure(win, 'bar', mode, layer)
        win.set_resizable(False)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        win.add(body)
        toggle = Gtk.ToggleButton()
        body.add(toggle)
        menu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        menu.set_border_width(4)
        body.add(menu)
        rows = Gtk.Label()
        menu.add(rows)
        from gi.repository import Gdk
        from ui_language import preference_path
        import json
        from tempfile import NamedTemporaryFile
        path = preference_path().with_name('bar.json')
        prefs = settings(path)
        label = Gtk.Label()
        toggle.add(label)
        css = Gtk.CssProvider()
        toggle.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        display = win.get_display()
        latest = {}
        def render(target, style, config):
            lines = bar_lines(latest,config['layout'],config['show_clock'])
            target.set_markup('\n'.join('<span foreground="%s" size="%s%%">%s</span>' % (config[key],config['size'],GLib.markup_escape_text(value)) for key,value in lines))
            style.load_from_data(('button { background-image: none; background-color: %s; }' % config['box']).encode())

        def position(*_):
            if mode == 'window':
                return
            idx = prefs['monitor']
            monitor = (display.get_monitor(idx) if 0 <= idx < display.get_n_monitors() else None)
            monitor = monitor or display.get_primary_monitor() or display.get_monitor(0)
            if not monitor:
                return
            area = monitor.get_workarea() if mode == 'x11' else monitor.get_geometry()
            width, height = win.get_size()
            mx, my = max(0,area.width-width), max(0,area.height-height)
            edge = prefs['edge']
            x,y = {'top':(mx//2,6),'bottom':(mx//2,my-6),'left':(6,my//2),
                   'right':(mx-6,my//2),'free':(prefs['x'],prefs['y'])}[edge]
            x,y = max(0,min(mx,x)),max(0,min(my,y))
            if mode == 'x11':
                win.move(area.x+x,area.y+y)
            else:
                layer.set_monitor(win,monitor)
                for name in EDGES[:4]:
                    side = getattr(layer.Edge,name.upper())
                    active = name == edge or (edge == 'free' and name in ('top','left'))
                    layer.set_anchor(win, side, active)
                    layer.set_margin(win, side, (x if name=='left' else y) if edge=='free' and active else 6 if active else 0)

        def action(label, callback):
            button = Gtk.Button(label=tr(label))
            button.connect('clicked', callback)
            menu.add(button)

        def edit(*_):
            dialog = Gtk.Dialog(title=tr('Bar settings'), transient_for=win, modal=True)
            dialog.add_buttons(tr('Cancel'), Gtk.ResponseType.CANCEL, tr('Apply'), Gtk.ResponseType.OK)
            grid = Gtk.Grid(column_spacing=10,row_spacing=6,margin=12)
            dialog.get_content_area().add(grid)
            readers = {}
            fields = []
            def field(key,title,widget,read):
                row = len(readers)
                grid.attach(Gtk.Label(label=tr(title), xalign=0),0,row,1,1)
                grid.attach(widget,1,row,1,1)
                readers[key] = read
                fields.append(widget)
            def choice(key,title,options):
                widget = Gtk.ComboBoxText()
                for value,name in options:
                    widget.append(str(value),tr(name))
                if not widget.set_active_id(str(prefs[key])):
                    widget.set_active(0)
                field(key,title,widget,widget.get_active_id)
            choice('layout','Countdown row',[(v,v.title()) for v in LAYOUTS])
            for key,title in [('time','Prayer time'),('countdown','Countdown'),('box','Box background')]:
                color = Gdk.RGBA(); color.parse(prefs[key])
                picker = Gtk.ColorButton.new_with_rgba(color)
                def rgb(w=picker):
                    c = w.get_rgba()
                    return '#%02x%02x%02x' % tuple(round(255*n) for n in (c.red,c.green,c.blue))
                field(key,title,picker,rgb)
            if mode != 'window':
                choice('edge','Placement',[(v,'Left edge' if v=='left' else v.title()) for v in EDGES])
                monitors = [(-1,'Automatic')]
                for i in range(display.get_n_monitors()):
                    m = display.get_monitor(i)
                    monitors.append((i,f'{i+1}: {m.get_model() or "Monitor"}'))
                choice('monitor','Monitor',monitors)
                for key in ('x','y'):
                    spin = Gtk.SpinButton.new_with_range(0,65535,1)
                    spin.set_value(prefs[key]); field(key,'Free '+key.upper(),spin,spin.get_value_as_int)
            show = Gtk.CheckButton();show.set_active(prefs['show_clock']);field('show_clock','Show clock',show,show.get_active)
            color=Gdk.RGBA();color.parse(prefs['clock']);picker=Gtk.ColorButton.new_with_rgba(color)
            field('clock','Clock color',picker,lambda:rgb(picker))
            size=Gtk.SpinButton.new_with_range(65,150,1);size.set_value(prefs['size']);field('size','Text size (%)',size,size.get_value_as_int)
            row=len(readers)
            if mode == 'window':
                grid.attach(Gtk.Label(label=tr('Your desktop positions this window.')),0,row,2,1);row+=1
            grid.attach(Gtk.Label(label=tr('Live preview')),0,row,2,1)
            preview=Gtk.Button();preview.set_halign(Gtk.Align.CENTER);sample=Gtk.Label();sample.get_accessible().set_name(tr('Prayer box live preview'));preview.add(sample);preview_css=Gtk.CssProvider();preview.get_style_context().add_provider(preview_css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION);grid.attach(preview,0,row+1,2,1)
            def draft():
                return {**prefs,**{k:fn() for k,fn in readers.items()}}
            def preview_update(*_):render(sample,preview_css,draft())
            for widget in fields:
                signal='notify::rgba' if isinstance(widget,Gtk.ColorButton) else 'value-changed' if isinstance(widget,Gtk.SpinButton) else 'toggled' if isinstance(widget,Gtk.CheckButton) else 'changed'
                widget.connect(signal,preview_update)
            preview_update()
            dialog.show_all()
            if dialog.run() == Gtk.ResponseType.OK:
                prefs.update(draft())
                prefs['monitor'] = int(prefs['monitor'])
                try:
                    path.parent.mkdir(parents=True,exist_ok=True)
                    with NamedTemporaryFile('w',dir=path.parent,delete=False) as f:
                        json.dump(prefs,f)
                    os.replace(f.name,path)
                except OSError as exc:
                    print(exc,file=sys.stderr)
                paint(); toggle.set_active(False); update(); position()
            dialog.destroy()
        action('Bar settings',edit)
        def open_board(*_):
            toggle.set_active(False)
            subprocess.Popen([sys.executable,str(Path(__file__).with_name('view.py'))])
        action('Open board', open_board)
        action('Close bar', lambda *_: win.destroy())
        def update():
            try:
                snap = source()
            except (ValueError, OSError, KeyError, TypeError):
                snap = {}
            latest.clear();latest.update(snap);render(label,css,prefs)
            rows.set_text(timetable(snap))
            return True
        def disclose(*_):
            menu.set_visible(toggle.get_active())
            update()
        def paint():
            css.load_from_data(('button { background-image: none; background-color: %s; }' % prefs['box']).encode())
        paint()
        toggle.connect('toggled', disclose)
        update()
        win.connect('size-allocate', position)
        if mode != 'window':
            screen = win.get_screen()
            monitor_handler = screen.connect('monitors-changed', position)
            win.connect('destroy', lambda *_: screen.disconnect(monitor_handler))
        position()
        win.show_all()
        menu.hide()
        watch_preference(GLib)
        timer = GLib.timeout_add_seconds(1, update)
        win.connect('destroy', lambda *_: GLib.source_remove(timer))
    app.connect('activate', activate)
    return app.run(sys.argv[:1])


if __name__ == '__main__':
    from data import snapshot
    print(panel(snapshot(),sys.argv[1]))
