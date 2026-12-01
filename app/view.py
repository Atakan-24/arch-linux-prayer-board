#!/usr/bin/env python3
"""Vollbildanzeige für Fazilet · Kairo. Start: /usr/bin/python3 view.py"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import json, subprocess
from ui_language import tr
import ui_language as ui
from pathlib import Path
from functools import lru_cache
from datetime import timedelta
import logging
import re
import sys
import board_appearance as appearance
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

def live_color_button(Gtk,Gdk):
    import colorsys
    class WheelButton(Gtk.ColorButton):
        def do_clicked(self):
            parent=self.get_toplevel();pop=Gtk.Dialog(title=tr('Color studio'),transient_for=parent,modal=True);pop.set_destroy_with_parent(True);pop.add_button(tr('Done'),Gtk.ResponseType.OK);box=pop.get_content_area();box.set_border_width(10);tabs=Gtk.Notebook();box.add(tabs);square=Gtk.ColorChooserWidget();square.set_use_alpha(False);square.set_property('show-editor',True);square.get_accessible().set_name(tr('Color square'));tabs.append_page(square,Gtk.Label(label=tr('Square')));wheel=Gtk.HSV();wheel.set_metrics(262,24);wheel.set_size_request(280,280);wheel.get_accessible().set_name(tr('Live color wheel'));tabs.append_page(wheel,Gtk.Label(label=tr('Wheel')));c=self.get_rgba();square.set_rgba(c);wheel.set_color(*colorsys.rgb_to_hsv(c.red,c.green,c.blue));busy=[False]
            def changed(source,*_):
                if busy[0]:return
                busy[0]=True
                try:
                    if source is wheel:
                        c=Gdk.RGBA();c.red,c.green,c.blue=colorsys.hsv_to_rgb(*wheel.get_color());c.alpha=1;square.set_rgba(c)
                    else:
                        c=square.get_rgba();wheel.set_color(*colorsys.rgb_to_hsv(c.red,c.green,c.blue))
                    self.set_rgba(c);self.emit('color-set')
                finally:busy[0]=False
            pip=Gtk.Button(label=tr('Pick from screen'));box.pack_start(pip,False,False,2)
            def eyedrop(*_):
                try:raw=subprocess.run(['/usr/bin/xcolor','-f','hex'],capture_output=True,text=True,timeout=45).stdout.strip().lstrip('#')
                except (OSError,subprocess.TimeoutExpired):return
                if re.fullmatch('[0-9a-fA-F]{6}',raw):
                    c=Gdk.RGBA();c.parse('#'+raw);square.set_rgba(c)
            pip.connect('clicked',eyedrop)
            wheel.connect('changed',changed);square.connect('notify::rgba',changed);pop.connect('response',lambda *_:pop.destroy());pop.show_all();pop.present()
    return WheelButton

def english_prayer_name(mode,is_next,flipped):
    return bool(flipped) ^ (is_next if mode==1 else not is_next if mode==2 else False)

def prayer_accent(index,phase):
    if phase=='warn':return '#ffdc9b'
    if phase=='pulse':return '#ffad88'
    return ('#b6e6db','#a9d8ff','#ffe6a7','#c9dfaa','#e0c6ff','#ffbc99','#bac9ff')[index%7]

def last_ten(seconds):return isinstance(seconds,(int,float)) and 0<seconds<=600

def card_lift(active,still):return 0 if still or not active else 8

def bounce_axis(start,size,extent,distance):
    span=max(0,extent-size)
    if not span:return extent/2
    u=(max(0,min(span,start-size/2))+distance)%(2*span)
    return size/2+(u if u<=span else 2*span-u)

def wave_axis(mode,size):
    return {5:(0,size,size,0),6:(0,0,size,0),7:(size,0,0,0),8:(0,size,0,0)}[mode]

def wave_mask(cairo,mode,size,alpha,progress,width=.30,contrast=.66):
    x1,y1,x2,y2=wave_axis(mode,size);center=progress%1
    g=cairo.LinearGradient(x1,y1,x2,y2);g.set_extend(cairo.EXTEND_PAD)
    for t in sorted({0.,1.,*[max(0.,min(1.,center+i*width/8)) for i in range(-8,9)]}):
        a=max(0.,1.-abs(t-center)/width);g.add_color_stop_rgba(t,1,1,1,alpha*(1-contrast+contrast*a*a*(3-2*a)))
    return g

def wave_seconds(fx):
    return 60 / max(1,min(180,fx.get('wave_speed',60/max(1,fx.get('wave_period',4)))))

def animation_fps(fx):
    fps=fx.get('rain_fps',24)
    return min(fps,8) if fx.get('cpu_saver',False) else fps

def frame_ms(fps):return max(16,round(1000/max(8,min(60,int(fps)))))

def seconds_card_fill(key,sec,choice,base):
    if not choice or not key:return base
    prefix,_,idx=key.partition(':')
    if prefix=='legend-word':return 0
    if prefix not in ('quiz-big','quiz-big-open','quiz-answer','quiz-small') or not idx.isdigit():return base
    active=int(idx)==sec+1 or prefix in ('quiz-big-open','quiz-answer','quiz-small')
    return 3 if choice==3 or (choice==1 and active) or (choice==2 and not active) else 0

def board_fill(fx,scope):
    numeric={'Time left','Local time','Prayer times'}
    def fill(is_number):return 3 if scope=='all' or (scope=='numbers' and is_number) else 0
    for group,value in fx['bereiche'].items():value[0]=fill(group in numeric)
    for key,value in fx.get('elements',{}).items():value[0]=fill(key.split(':')[0] in ('digits','prayer-time','quiz-big','quiz-small','quiz-answer'))
    # Card digits share a section with pronunciation; override only those numeric labels.
    for prefix in ('quiz-big','quiz-small','quiz-answer'):
        for i in range(1,12):
            key=f'{prefix}:{i}';v=fx.setdefault('elements',{}).setdefault(key,list(fx['bereiche']['Number cards']));v[0]=fill(True)
    fx['next_fill']={};fx['board_scope']=scope

def next_prayer_fill(base,rule,active):
    return rule if active and rule in (0,1,2,3) else base

def left_swatches(current):
    return [('Mint','#b6e6db'),('Amber','#ffdc9b'),('Peach','#ffbd90'),('Current gold',current),('White','#ffffff')]

WEEKDAYS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')
DASH = '—'


@dataclass(frozen=True)
class Page:
    date: str
    clock: str
    rows: tuple
    active: int | None
    next_name: str
    next_time: str
    countdown: str
    phase: str
    hint: str = ''


def short_date(iso):
    d=date.fromisoformat(iso)
    if ui.LANGUAGE=='de':return ui.german_date(d)
    return f"{('Mon','Tue','Wed','Thu','Fri','Sat','Sun')[d.weekday()]} {d.day} {('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')[d.month-1]} {d.year}"


def present(snap):
    """Format a data.snapshot() without consulting the host clock or locale."""
    day = date.fromisoformat(snap['date'])
    day_text = f'{WEEKDAYS[day.weekday()]}, {day.day}. {MONTHS[day.month - 1]} {day.year}'
    clock = snap['clock']
    rows = tuple((n, t) for n, t in snap['rows']) if snap['available'] else ()
    hint = snap.get('hinweis') or ''
    name, time = snap.get('next_label'), snap.get('next_time')
    if not rows or not name or not time or snap.get('remaining') is None:
        return Page(day_text, clock, rows, None, 'Unavailable', DASH, DASH, 'normal', hint)

    next_date = snap.get('next_date')
    is_today = next_date == snap['date'] if next_date else time >= clock[:5]
    active = next((i for i, row in enumerate(rows) if row == (name, time)), None) if is_today else None
    if next_date and not is_today:
        target = date.fromisoformat(next_date)
        when = 'tomorrow' if (target - day).days == 1 else f'{target.day}. {MONTHS[target.month - 1]}'
        name = f'{name} · {when}'

    hours, rest = divmod(snap['remaining'], 3600)
    minutes, seconds = divmod(rest, 60)
    phase = snap['phase'] if snap['phase'] in ('warn', 'pulse') else 'normal'
    return Page(day_text, clock, rows, active, name, time, f'{hours:02d}:{minutes:02d}:{seconds:02d}',
                phase, hint)


def unavailable(now=None):
    """A missing timetable does not invalidate the real Cairo wall clock."""
    try:
        zone = ZoneInfo('Africa/Cairo')
    except ZoneInfoNotFoundError:
        return Page('Date unavailable', '--:--:--', (), None, 'Unavailable', DASH, DASH, 'normal')
    local = datetime.now(zone) if now is None else now.astimezone(zone)
    return present({'available': False, 'date': local.date().isoformat(), 'clock': local.strftime('%H:%M:%S')})


PRAYER_LATIN={'Imsak': 'Imsak', 'Fajr': 'Fajr', 'Sonnenaufgang': 'Schurūq', 'Dhuhr': 'Dhuhr', 'Asr': 'Asr', 'Maghrib': 'Maghrib', 'Ischa': 'Ischa'}
AR_NAMES={'Imsak':'الْإِمْسَاك','Fajr':'الْفَجْر','Sonnenaufgang':'الشُّرُوق','Dhuhr':'الظُّهْر','Asr':'الْعَصْر','Maghrib':'الْمَغْرِب','Ischa':'الْعِشَاء'}
EASTERN=str.maketrans('0123456789','٠١٢٣٤٥٦٧٨٩')

@lru_cache(maxsize=2)
def events(iso):
    day=date.fromisoformat(iso);js="const f=new Intl.DateTimeFormat('en-u-ca-islamic-umalqura',{timeZone:'UTC',year:'numeric',month:'numeric',day:'numeric'});let d=new Date(process.argv[1]+'T12:00:00Z');for(let i=0;i<365;i++,d.setUTCDate(d.getUTCDate()+1)){let p=Object.fromEntries(f.formatToParts(d).map(x=>[x.type,x.value]));console.log([p.month,p.day,p.year].join(' '))}"
    annual={(1,1):'Islamic New Year',(1,10):'Ashura',(9,1):'Start of Ramadan',(10,1):'Eid al-Fitr',(12,9):'Day of Arafah',(12,10):'Eid al-Adha'};out=[];trio=None
    for i,line in enumerate(subprocess.check_output(['/usr/bin/node','-e',js,iso],text=True,timeout=4).splitlines()):
        m,d,y=map(int,line.split());names=[annual[m,d]] if (m,d) in annual else [];civil=day+timedelta(days=i)
        if 13<=d<=15:
            if trio is None:trio=m,y
            if trio==(m,y):names.append(f'White Day {d-12}/3')
        when=('today' if not i else 'tomorrow' if i==1 else f'in {i} days');out.extend((n,when,f'{short_date(civil.isoformat())} · {d}.{m}.{y} AH') for n in names)
    return out

def in_window(now,events,lead):
    return any(t-lead*60<=now<t+600 for t in events)

def arch_outline(c):
    # One closed contour. The archway opens at the bottom; there are no separate marks.
    c.move_to(.50,.035);c.curve_to(.475,.105,.446,.173,.405,.247);c.line_to(.465,.302);c.line_to(.393,.271);c.curve_to(.315,.426,.17,.725,.046,.947);c.curve_to(.180,.865,.292,.813,.374,.791);c.curve_to(.367,.69,.411,.59,.484,.588);c.curve_to(.577,.575,.620,.695,.611,.790);c.curve_to(.706,.813,.830,.881,.955,.947);c.line_to(.767,.605);c.line_to(.722,.579);c.line_to(.759,.590);c.curve_to(.653,.396,.560,.202,.50,.035);c.close_path()

def logo_cell(c,j,i,mode,motion,phase,rgb,dx,dy,terminal):
    z=(j*17+i*23+i*j+(phase if motion in (1,4) else 0))%10;v=.76+.24*z/9;c.set_source_rgb(*(q*v for q in rgb));c.move_to(j*dx,(i+(.78 if terminal else .85))*dy);c.set_font_size(dy*.85 if terminal else min(dx*1.36,dy));artglyph(c,'□' if mode==4 else str(z).translate(EASTERN) if ((mode==2 or (mode==3 and (j+i)%2)) != bool(motion in (2,4) and phase%2)) else str(z))

def artglyph(c,ch):
    c.select_font_face('Amiri' if '٠'<=ch<='٩' else 'DejaVu Sans',0,1);c.show_text(ch)

def automatic(mode,manual,isnext):return manual if mode==0 else isnext if mode==1 else not isnext

CSS = """
.kairo .slot.on {background-color:transparent;border:0;box-shadow:none;}
.kairo button.second-hit {background-image:none;background-color:#503713;box-shadow:inset 0 0 0 3px #ffc83d;}
window.kairo, .kairo { background-color: #000; background-image: none; }
.kairo label { color: #f4f1e9; font-family: 'DejaVu Sans', sans-serif; }
.kairo popover label { color: @theme_fg_color; }
.kairo .title { font-size: 43px; font-weight: bold; }
.kairo .ornament, .kairo .sub { color: #d3b780; font-size: 27px; }
.kairo .head { color: #cbb788; font-size: 30px; font-weight: bold; }
.kairo .cal { color: #edeadf; font-size: 35px; }
.kairo .hijri { color: #ffe3a7; font-size: 55px; font-weight: bold; }
.kairo .arabname { font-family: 'Amiri'; font-size: 63px; font-weight: bold; color: #fff8e9; }
.kairo .time-title { font-size: 52px; font-weight: bold; color: #fff8e9; }
.kairo .time-title-ar { font-family: 'Amiri'; font-size: 65px; font-weight: bold; color: #fff8e9; }
.kairo .remaining label { color: #ffe3a3; }
.kairo .gear label {font-size:32px;}
.kairo .eventbtn label {font-size:23px;}
.kairo .quiz-big {font-family: 'DejaVu Sans';font-size: 119px;font-weight:bold;color:#ffe3a3;}
.kairo .quiz-answer {font-family: 'DejaVu Sans';font-size: 78px;font-weight:bold;color:#ffe3a3;}
.kairo .quiz-small {font-size:34px;color:#fff8e9;}
.kairo .legend-number { font-family: 'DejaVu Sans'; font-weight: bold; font-size: 44px; color: #ffe3a3; }
.kairo .ptime.easttime { font-family: 'DejaVu Sans'; }
.kairo button.switch { background: transparent; border: 0; padding: 0; margin: 0; box-shadow: none; }
.kairo .solo .arabname,.kairo .solo .pname {font-size: 76px;}
.kairo .legend-word { font-size: 31px; color: #fff8e9; }
.kairo .legend-head { font-size: 22px; color: #fff8e9; }
.kairo .next { color: #f5f1e7; font-size: 43px; font-weight: bold; }
.kairo .count { color: #ffdf9b; }
.kairo .info { color: #c6cdc7; font-size: 29px; }
.kairo .slot { border-bottom: 0 solid transparent; }
.kairo .pname { font-family: 'DejaVu Sans Condensed', sans-serif; font-size: 63px; font-weight: bold; }
.kairo .long-name { font-size: 63px; }
.kairo .long-arabic { font-size: 61px; }
.kairo .ptime { font-family: 'DejaVu Sans Condensed', sans-serif; font-size: 96px; font-weight: bold; }
.kairo .on .pname, .kairo .on .ptime, .kairo .on .arabname { color: #ffdf9b; }
.kairo .line { background-color: #594e35; }
.kairo button.close-view { padding: 4px 12px; border: 1px solid #49483f; border-radius: 5px; background: #000; box-shadow: none; }
.kairo button.close-view label { color: #c9c8bf; font-size: 21px; }
"""

def make_application(source,wall=False):
    import os
    os.environ['LANGUAGE']=ui.LANGUAGE
    import gi
    gi.require_version('Gtk','3.0');gi.require_version('Gdk','3.0')
    gi.require_version('PangoCairo','1.0')
    from gi.repository import Gtk,Gdk,GLib,Pango,PangoCairo

    def style(w,cls):
        w.get_style_context().add_class(cls);return w

    WheelButton=live_color_button(Gtk,Gdk)
    def activate(app):
        import data as citydata
        old=app.get_active_window()
        if old:
            if not wall:old.fullscreen();old.present()
            return
        win=style(Gtk.ApplicationWindow(application=app,title=tr('Prayer Times · ')+tr(citydata.CITY)),'kairo');win.set_decorated(False)
        if wall:
            from board_platform import backend, configure, restack_bspwm, wallpaper_supported
            mode,shell=backend(win.get_display())
            if not wallpaper_supported(win,mode):
                print('Wallpaper unavailable: no safe desktop layer. Use --bar instead.',file=sys.stderr);win.destroy();return
            win.set_title(tr('Prayer Board · Wallpaper'));configure(win,'wall',mode,shell)
        disp=win.get_display(); mon=disp.get_primary_monitor() or disp.get_monitor(0); geo=mon.get_geometry(); scale=min(geo.width/1920,geo.height/1080)*(.82 if wall else .87)
        def px(n):return max(1,round(n*scale))
        css=Gtk.CssProvider();css.load_from_data(re.sub(r'\d+(?=px)',lambda m:str(px(int(m[0]))),CSS).encode()); screen=win.get_screen(); Gtk.StyleContext.add_provider_for_screen(screen,css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        directory=Path.home()/'.config/arch-prayer-board';profile=appearance.defaults(appearance.profile(directory));palpath=directory/'farben.json';preset=directory/'stil-wueste.json';sand=profile['farben.json'];palette=sand.copy();pcss=Gtk.CssProvider();Gtk.StyleContext.add_provider_for_screen(screen,pcss,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+1)
        def rgbhex(v):return tuple(int(v[i:i+2],16)/255 for i in (1,3,5))
        def palcss():
            selectors={'Prayer names':'.pname,.arabname','Next prayer time':'.on .arabname,.on .pname','Time left':'.remaining label','Header':'.cal,.title,.eventbtn label,.gear label,.close-view label','Hijri date':'.hijri','Headings':'.time-title,.time-title-ar','Number cards':'.legend-word,.legend-head,.quiz-big,.quiz-small,.quiz-answer'};text='window.kairo {background-color:'+palette['Background']+';}';text+=''.join(','.join('.kairo '+s for s in sel.split(','))+' {color:'+palette[k]+';}' for k,sel in selectors.items());text+='.kairo .line {background-color:'+palette['Dividers']+';} .kairo .slot {border-color:'+palette['Dividers']+';}';pcss.load_from_data(text.encode());win.queue_draw()
        def readpal():
            try:
                v=json.loads(palpath.read_text());assert all(re.fullmatch('#[0-9a-fA-F]{6}',v[k]) for k in sand)
                if v!=palette:palette.update(v);palcss()
            except (OSError,ValueError,KeyError,TypeError,AssertionError):pass
        def store(p,v):
            directory.mkdir(exist_ok=True,parents=True);tmp=p.with_suffix('.part');tmp.write_text(json.dumps(v));tmp.replace(p)
        readpal();palcss()
        def box(vertical=False,gap=0,equal=False):return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=px(gap) if gap else 0,homogeneous=equal)
        import board_controls as controls
        import board_readout as readout
        readout_path=directory/'readouts.json'
        readprefs=readout.read(readout_path,profile['readouts.json'])
        import cairo,time
        power_path = directory / 'display-power.json'
        power, render_idle = {}, [False, False]
        last_input = [time.monotonic()]
        def read_power():
            try:
                prefs = json.loads(power_path.read_text())
                return prefs if isinstance(prefs, dict) else {}
            except (ValueError, OSError):
                return {}
        power.update(read_power())
        def activity(*_):
            last_input[0] = time.monotonic()
            return False
        frozen = [0.]
        def art_time():
            return frozen[0] if render_idle[0] else time.monotonic()
        win.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.SCROLL_MASK)
        for signal in ('motion-notify-event','key-press-event','button-press-event','scroll-event','focus-in-event'):
            win.connect(signal, activity)
        fxpath=directory/'kunst.json';groups_fx=list(appearance.GROUPS);fx=profile['kunst.json'];tiles={};targets=[]
        def readfx():
            try:
                v=json.loads(fxpath.read_text());assert 0<=v['bewegung']<=8 and 1<=v['tempo']<=10 and all(len(v['bereiche'][k])==7 for k in groups_fx);fx.update(v);fx['regen']=list(fx['regen'][:11])+([10] if len(fx['regen'])==10 else [])
            except (OSError,ValueError,KeyError,TypeError,AssertionError):pass
        readfx()
        def writefx():
            fxpath.parent.mkdir(exist_ok=True,parents=True);temp=fxpath.with_suffix('.tmp');temp.write_text(json.dumps(fx));temp.replace(fxpath);win.queue_draw()
        urgent=[False];card_second=[-1];activekeys=set();accent_index=[0];leftphase=['normal'];parts={};counts={}
        def tag(w,g,kind,title=''):
            counts[kind]=counts.get(kind,0)+1;key=kind+':'+str(counts[kind]);parts[w]=(key,g,title or g);return w
        active_preview={};previews={}
        def custom(key):return previews.get(key) or fx.get('elements',{}).get(key)
        def ink(cr,lay,g,key=None):
            mode,opacity,step,zoom,dx,dy,color=custom(key) or fx['bereiche'][g]
            if g in ('Local time','Time left'):
                mode={'plain':0,'micro':3}.get(readprefs['clock' if g=='Local time' else 'left']['fill'],mode)
            mode=next_prayer_fill(mode,fx.get('next_fill',{}).get(key),key in activekeys)
            mode=seconds_card_fill(key,card_second[0],fx.get('card_texture',0),mode)
            auto=g in ('Time left','Local time','Prayer times') and fx.get('left_auto',{}).get(key,False)
            if auto:color=dict(left_swatches(color))[{'normal':'Mint','warn':'Amber','pulse':'Peach'}.get(leftphase[0],'Mint')]
            linked=fx.get('prayer_accents',False) and (key in activekeys or g in ('Time left','Local time'))
            if linked:color={'normal':'#ffe3a3','warn':'#efc587','pulse':'#e9ae6b'}[leftphase[0]] if g=='Time left' or key in activekeys else prayer_accent(accent_index[0],leftphase[0])
            if key in previews:color=previews[key][6]
            elif fx.get('fixed_ink',{}).get(key) and not auto:color=(custom(key) or fx['bereiche'][g])[6]
            active_color=active_preview.get('color',fx.get('next_color')) if key in activekeys else None
            if active_color and key not in previews:color=active_color
            timed_red=urgent[0] and (g=='Time left' or key in activekeys) and key not in previews and not active_preview
            if timed_red:color=fx.get('urgent_red','#710303')
            if not mode:
                if not timed_red and not active_color and not linked and not auto and not custom(key) and not fx.get('eigenfarbe',{}).get(g):PangoCairo.show_layout(cr,lay);return
                cr.save();x,y=cr.get_current_point();r=lay.get_pixel_extents()[0];cx=x+r.x+r.width/2;cy=y+r.y+r.height/2;cr.translate(dx+cx,dy+cy);cr.scale(zoom/100,zoom/100);cr.translate(-cx,-cy);cr.move_to(x,y);cr.set_source_rgba(*(int(color[i:i+2],16)/255 for i in (1,3,5)),opacity/100);PangoCairo.show_layout(cr,lay);cr.restore();return
            x,y=cr.get_current_point();ex=lay.get_pixel_extents()[0];cx=x+ex.x+ex.width/2;cy=y+ex.y+ex.height/2;cr.save();cr.translate(dx+cx,dy+cy);cr.scale(zoom/100,zoom/100);cr.translate(-cx,-cy);cr.move_to(x,y);PangoCairo.layout_path(cr,lay);cr.clip();_,height=cr.user_to_device_distance(0,ex.height);cr.identity_matrix()
            if g in ('Prayer times','Number cards') and mode in (1,2,3):
                # Reuse the artwork brush; do not add the solid-text underlay.
                dxcell=max(3,round(art[3]/max(20,math.sqrt(art[6]*5))));dycell=max(4,round(dxcell/.68));terminal=fx.get('terminal_logo',False);key=('arch-brush',mode,dxcell,dycell,color,terminal)
                if key not in tiles:
                    if len(tiles)>30:tiles.clear()
                    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,dxcell*10,dycell*10);brush=cairo.Context(surf);rgb=tuple(int(color[i:i+2],16)/255 for i in (1,3,5))
                    for row in range(10):
                        for col in range(10):logo_cell(brush,col,row,mode,0,0,rgb,dxcell,dycell,terminal)
                    pat=cairo.SurfacePattern(surf);pat.set_extend(cairo.EXTEND_REPEAT);tiles[key]=pat
                cr.set_source(tiles[key]);cr.paint_with_alpha(opacity/100);cr.restore();return
            if abs(height)<65 or g in ('Prayer times','Number cards'):
                # Keep thin strokes and Arabic vowel marks continuous beneath the numeral texture.
                strength=max(.6 if lay.get_text()=='٠' else .34,min(.84,1-abs(height)/100));cr.set_source_rgba(*(int(color[i:i+2],16)/255 for i in (1,3,5)),strength*opacity/100);cr.paint();step=min(step,max(3,round(abs(height)/7)))
            key=(mode,step,color)
            if key not in tiles:
                if len(tiles)>30:tiles.clear()
                tile=cairo.ImageSurface(cairo.FORMAT_ARGB32,step*8,step*8);c=cairo.Context(tile);c.select_font_face('DejaVu Sans',0,1);c.set_font_size(step*1.14);c.set_source_rgb(*(int(color[i:i+2],16)/255 for i in (1,3,5)))
                for j in range(8):
                    for i in range(8):
                        n=str((i*7+j*3+i*j)%10);c.move_to(step*i,step*(j+.9));artglyph(c,n.translate(EASTERN) if mode==2 or (mode==3 and (i+j)%2) else n)
                pat=cairo.SurfacePattern(tile);pat.set_extend(cairo.EXTEND_REPEAT);tiles[key]=pat
            cr.set_source(tiles[key]);cr.paint_with_alpha(opacity/100);cr.restore()
        def lbl(cls,text='',align=.5):
            w=style(Gtk.Label(label=tr(text)),cls);w.set_xalign(align);g='Prayer names' if cls in ('arabname','pname') else 'Number cards' if cls.startswith(('quiz','legend')) else 'Headings' if cls.startswith('time-title') else 'Header'
            tag(w,g,cls,text or g)
            def drawlabel(o,cr):
                if not (g=='Number cards' and fx.get('card_texture')) and not ((fx.get('prayer_accents',False) or fx.get('next_color') or active_preview) and parts[o][0] in activekeys) and not (parts[o][0] in activekeys and parts[o][0] in fx.get('next_fill',{})) and not custom(parts[o][0]) and not fx['bereiche'][g][0] and not fx.get('eigenfarbe',{}).get(g):return False
                x,y=o.get_layout_offsets();alloc=o.get_allocation();cr.move_to(x-alloc.x,y-alloc.y);ink(cr,o.get_layout(),g,parts[o][0]);return True
            w.connect('draw',drawlabel);return w
        def pad(w,x,y):w.set_margin_start(px(x));w.set_margin_end(px(x));w.set_margin_top(px(y));w.set_margin_bottom(px(y))
        def put(w,v):
            if w.get_text()!=v:w.set_text(v)
        def number(template,cls='time',limit=205):
            # The overlay's empty base supplies geometry; its text cannot expand a grid cell.
            host=Gtk.Overlay();base=Gtk.DrawingArea();host.add(base);host.set_hexpand(True);host.set_vexpand(True)
            text=lbl(cls,align=0);text.set_valign(Gtk.Align.FILL);text.set_halign(Gtk.Align.FILL);text.set_yalign(.5);host.add_overlay(text)
            layout=text.create_pango_layout(template);font=Pango.FontDescription.from_string('DejaVu Sans Condensed Bold');last=[None,None]
            def fit(_,alloc):
                if (alloc.width,alloc.height)==last[0] or min(alloc.width,alloc.height)<8:return
                last[0]=(alloc.width,alloc.height);width=alloc.width-px(12);height=alloc.height-px(6);lo=1;hi=max(2,min(px(limit),alloc.height*2))
                while lo<hi:
                    mid=(lo+hi+1)//2;font.set_absolute_size(mid*Pango.SCALE);layout.set_font_description(font);ink,logical=layout.get_pixel_extents()
                    if max(logical.width,ink.x+ink.width)<=width and max(logical.height,ink.y+ink.height)<=height:lo=mid
                    else:hi=mid-1
                if last[1]!=lo:
                    last[1]=lo;font.set_absolute_size(lo*Pango.SCALE);attrs=Pango.AttrList();attrs.insert(Pango.attr_font_desc_new(font));text.set_attributes(attrs)
            host.connect('size-allocate',fit);return host,text
        import math
        root=box(True,6);pad(root,48,12);root.set_margin_top(56);root.set_margin_bottom(54);rainbase=box(True);win.add(rainbase);rainbase.pack_start(root,True,True,0);baseart=root;frontart=win
        def line(vertical=False):
            w=style(Gtk.Box(),'line');w.set_size_request(px(1) if vertical else -1,-1 if vertical else px(1));return w
        header=box(gap=18);root.pack_start(header,False,False,0)
        citylabel=lbl('title','Location',0)
        if wall:header.pack_start(citylabel,False,False,0)
        else:
            locbtn=style(Gtk.Button(),'switch');locbtn.set_relief(Gtk.ReliefStyle.NONE);locbtn.get_accessible().set_name(tr('Location'));locbtn.set_tooltip_text(tr('Choose country and city'));locbtn.add(citylabel);locbtn.connect('clicked',lambda *_:subprocess.Popen([sys.executable,str(Path(__file__).with_name('city-picker.py'))]));header.pack_start(locbtn,False,False,0)
        date_label=lbl('cal');header.pack_start(date_label,False,False,0);eventbtn=style(Gtk.MenuButton(),'eventbtn');header.pack_start(eventbtn,False,False,0);eventbtn.set_halign(Gtk.Align.START);header.pack_start(box(),True,True,0);hijri=lbl('hijri');header.pack_start(hijri,False,False,0)
        close=style(Gtk.Button(label=tr('×')),'close-view');close.set_tooltip_text(tr('Close'));close.get_accessible().set_name(tr('Close'));close.set_valign(Gtk.Align.CENTER);close.connect('clicked',lambda *_:win.close());header.pack_end(close,False,False,0);root.pack_start(line(),False,False,0)
        gear=style(Gtk.MenuButton(label=tr('⚙')),'gear');gear.get_accessible().set_name(tr('Settings'));gear.set_tooltip_text(tr('Display settings'));header.pack_end(gear,False,False,0);pop=Gtk.Popover.new(gear);gear.set_popover(pop);panel=box(True,10);pad(panel,18,16);pop.add(panel)
        path=directory/'anzeige.json';defaults=profile['anzeige.json'];opts=defaults.copy();combos=[];groups=[('Prayer time numerals',['Manual · click each time','Next in Arabic-Indic · others Western','Next in Western · others Arabic-Indic']),('Prayer names and layout',['Both · standard order','Both · reverse order','Arabic only · larger','Latin script only · larger','Time on the right · click name for Arabic or transliteration']),('Countdown display',['Both · standard order','Both · reverse order','Arabic only · larger','Western numerals only · larger'])]
        try:
            saved=json.loads(path.read_text());assert len(saved)==3 and all(type(x) is int and 0<=x<len(g[1]) for x,g in zip(saved,groups));opts[:]=saved
        except (OSError,ValueError,TypeError,AssertionError):pass
        def choose(c,i):
            opts[i]=c.get_active();path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(opts));tmp.replace(path);apply();update()
        lang=Gtk.ComboBoxText();lang.get_accessible().set_name(tr('Prayer name language'));[lang.append_text(tr(t)) for t in ('Arabic · click to switch','Transliteration for next prayer · Arabic otherwise','Arabic for next prayer · transliteration otherwise')];lang.set_active(fx.get('name_language',1));lang.connect('changed',lambda w:(fx.update(name_language=w.get_active()),writefx(),update()));panel.pack_start(Gtk.Label(label=tr('Prayer name language')),False,False,0);panel.pack_start(lang,False,False,0)
        advanced=Gtk.Expander(label=tr('Advanced prayer-name layouts'));advancedbox=box(True,4);advanced.add(advancedbox);panel.pack_start(advanced,False,False,0)
        for i,(title,values) in enumerate(groups):
            parent=advancedbox if i==1 else panel
            parent.pack_start(Gtk.Label(label=tr(title)),False,False,0);c=Gtk.ComboBoxText();c.get_accessible().set_name(tr(title))
            for text in values:c.append_text(tr(text))
            c.set_active(opts[i]);c.connect('changed',choose,i);parent.pack_start(c,False,False,0);combos.append(c)
        import cairo
        from gi.repository import GdkPixbuf
        artpath=path.with_name('arch-art.json');art=profile['arch-art.json'];defaults_art=art.copy();cache={};stamp=[None]
        def loadart():
            try:
                d=json.loads(artpath.read_text())
                if len(d)==6:
                    m,x,y,s,o,f=d;side=1080*(.25+.0075*s);d=[m,round((1920-side)*x/100+side/2),round((1080-side)*y/100+side/2),max(850,round(side)),o,f,4800,'#ffe3a3']
                assert len(d)==8 and all(type(v) is int and lo<=v<=hi for v,(lo,hi) in zip(d[:7],[(0,5),(0,3840),(0,2160),(100,2200),(0,100),(0,1),(100,12000)])) and re.fullmatch('#[0-9a-fA-F]{6}',d[7]);art[:]=d
            except (AssertionError,OSError,TypeError,ValueError):pass
        loadart()
        def layer(w,c,fn):
            c.save()
            try:return fn(w,c)
            finally:c.restore()
        def geometry():
            x,y,size=art[1:4]
            if fx.get('bounce') and fx.get('animate_art',True):
                size=min(size,round(min(geo.width,geo.height)*fx.get('bounce_size',38)/100));d=art_time()*fx.get('bounce_speed',80);x=bounce_axis(x,size,geo.width,d);y=bounce_axis(y,size,geo.height,d*.73)
            return round(x),round(y),size
        def paintart(w,cr):
            mode,x,y,size,alpha,front,amount,color=art;x,y,size=geometry();color=controls.logo_color(color,fx.get('logo_brightness',100))
            if not mode or not alpha or (w==frontart)!=bool(front):return False
            if fx.get('animate_art',True) and fx.get('logo_pulse'):alpha*=.80+.20*math.cos(art_time()*fx['tempo']*.65)
            phase=int(art_time()*fx['tempo']/4);motion=fx['bewegung'] if fx.get('animate_art',True) else 0;phase=phase%10 if motion in (1,2,4) else 0;terminal_style=fx.get('terminal_logo',False);key=(mode,amount,color,phase,size,terminal_style)
            if mode==5:
                cr.translate(x,y);cr.rotate((art_time()*fx['tempo']*.06)%(2*math.pi) if motion in (3,4) else 0);cr.translate(-size/2,-size/2);cr.scale(size,size);arch_outline(cr);cr.set_source_rgb(*rgbhex(color));cr.clip();
                if motion>=5:cr.mask(wave_mask(cairo,motion,1,alpha/100,art_time()/wave_seconds(fx),fx.get('wave_width',30)/100,fx.get('wave_contrast',66)/100))
                else:cr.paint_with_alpha(alpha/100)
                return False
            if key not in cache:
                probe=cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8,1,1));probe.scale(1600,1600);arch_outline(probe);cols=max(20,int(math.sqrt(amount*5)))
                while True:
                    rows=round(cols*.68);dots=[(j,i) for i in range(rows) for j in range(cols) if probe.in_fill((j+.5)/cols,(i+.5)/rows)]
                    if len(dots)>=amount:break
                    cols+=max(2,cols//15)
                surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,size,size);c=cairo.Context(surf);c.scale(size,size);arch_outline(c);c.clip();c.scale(1/1600,1/1600);c.set_font_size(min(1600/cols*1.36,1600/rows));rgb=tuple(int(color[k:k+2],16)/255 for k in (1,3,5))
                for k in range(amount):
                    j,i=dots[(k*len(dots)+(k*131%amount))//amount];logo_cell(c,j,i,mode,motion,phase,rgb,1600/cols,1600/rows,terminal_style)
                if len(cache)>=3:cache.clear()
                cache[key]=surf
            cr.translate(x,y);cr.rotate((art_time()*fx['tempo']*.06)%(2*math.pi) if motion in (3,4) else 0);cr.translate(-size/2,-size/2);cr.set_source_surface(cache[key],0,0)
            if motion>=5:cr.mask(wave_mask(cairo,motion,size,alpha/100,art_time()/wave_seconds(fx),fx.get('wave_width',30)/100,fx.get('wave_contrast',66)/100))
            else:cr.paint_with_alpha(alpha/100)
            return False
        baseart.connect('draw',lambda w,c:layer(w,c,paintart));frontart.connect_after('draw',lambda w,c:layer(w,c,paintart))
        more=Gtk.MenuButton(label=tr('Arch artwork, brightness and keyboard…'));panel.pack_start(more,False,False,0);extras=Gtk.Popover.new(more);more.set_popover(extras);ap=box(True,6);pad(ap,14,10);extras.add(ap)
        def artchange(widget,i,combo):
            art[i]=('#%02x%02x%02x'%tuple(round(v*255) for v in (widget.get_rgba().red,widget.get_rgba().green,widget.get_rgba().blue))) if i==7 else widget.get_active() if combo else round(widget.get_value());artpath.parent.mkdir(exist_ok=True,parents=True);tmp=artpath.with_suffix('.tmp');tmp.write_text(json.dumps(art));tmp.replace(artpath);baseart.queue_draw();frontart.queue_draw()
        artwidgets=[]
        for i,(title,choices) in enumerate([('Arch artwork',['Off','Western · 0123','Arabic-Indic · ٠١٢٣','Mixed','Squares · □□□','Solid logo']),('Center X (px)',None),('Center Y (px)',None),('Size (px)',None),('Opacity',None),('Layer',['Behind the times','In front of the times']),('Number of digits',None),('Artwork color',None)]):
            row=box(gap=10);ap.pack_start(row,False,False,0);row.pack_start(Gtk.Label(label=tr(title)),False,False,0)
            if choices:
                control=Gtk.ComboBoxText()
                for item in choices:control.append_text(tr(item))
                control.set_active(art[i]);control.connect('changed',artchange,i,True)
            elif i==7:
                rgba=Gdk.RGBA();rgba.parse(art[i]);control=WheelButton(rgba=rgba);control.set_property('show-editor',True);control.connect('color-set',artchange,i,False)
            else:
                lo,hi={1:(0,geo.width),2:(0,geo.height),3:(100,2200),4:(0,100),6:(100,12000)}[i];control=Gtk.SpinButton.new_with_range(lo,hi,10 if i in (3,6) else 1);control.set_value(art[i]);control.set_size_request(170,-1);control.connect('value-changed',artchange,i,False)
            artwidgets.append(control);control.get_accessible().set_name(tr(title));row.pack_end(control,True,True,0)
        drag=Gtk.GestureDrag.new(win);drag.set_propagation_phase(Gtk.PropagationPhase.NONE);origin=[0,0]
        def startdrag(*_):origin[:]=art[1:3]
        def moved(_,dx,dy):artwidgets[1].set_value(origin[0]+dx);artwidgets[2].set_value(origin[1]+dy)
        drag.connect('drag-begin',startdrag);drag.connect('drag-update',moved);drag.connect('drag-end',lambda *_:drag.set_propagation_phase(Gtk.PropagationPhase.NONE));pick=Gtk.Button(label=tr('Drag the logo with the mouse'));ap.pack_start(pick,False,False,0);pick.connect('clicked',lambda *_:(extras.popdown(),pop.popdown(),drag.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)))
        win.connect('key-press-event',lambda w,e:(gear.set_active(True) or True) if not wall and e.keyval==Gdk.KEY_comma and e.state&Gdk.ModifierType.CONTROL_MASK else False)
        look=Gtk.CheckButton(label=tr('Terminal-style rows'));look.set_active(fx.get('terminal_logo',False));look.connect('toggled',lambda w:(fx.update(terminal_logo=w.get_active()),writefx()));ap.pack_start(look,False,False,0);details=box(gap=5);ap.pack_start(details,False,False,0)
        for text,countdigits in [('Coarse',180),('Medium',560),('Fine',1800),('Dense',4800)]:
            btn=Gtk.Button(label=tr(text));btn.connect('clicked',lambda _,n=countdigits:artwidgets[6].set_value(n));details.pack_start(btn,True,True,0)
        pulse=Gtk.CheckButton(label=tr('Pulse logo opacity'));pulse.set_active(fx.get('logo_pulse',False));pulse.connect('toggled',lambda w:(fx.update(logo_pulse=w.get_active()),writefx()));ap.pack_start(pulse,False,False,0)
        center=Gtk.Button(label=tr('Center the logo in front of the text'));center.connect('clicked',lambda *_:(artwidgets[1].set_value(geo.width//2),artwidgets[2].set_value(geo.height//2),artwidgets[5].set_active(1)));ap.pack_start(center,False,False,0)
        ap.show_all()
        fxbtn=Gtk.MenuButton(label=tr('Digit art and animation'));panel.pack_start(fxbtn,False,False,0);fp=Gtk.Popover.new(fxbtn);fxbtn.set_popover(fp);fb=box(True,4);pad(fb,12,10);fp.add(fb)
        def fxrow(title,w):
            r=box(gap=12);fb.pack_start(r,False,False,0);r.pack_start(Gtk.Label(label=tr(title)),False,False,0);r.pack_end(w,False,False,0);w.get_accessible().set_name(tr(title));return w
        def combo(title,items):
            c=Gtk.ComboBoxText();[c.append_text(tr(x)) for x in items];return fxrow(title,c)
        motionc=combo('Logo animation',['Still', 'Cycle digits', 'Alternate numeral systems', 'Rotate clockwise', 'Cycle, alternate and rotate', 'Wave · bottom left to top right', 'Wave · left to right', 'Wave · right to left', 'Wave · bottom to top']);motionc.set_active(fx['bewegung']);speed=fxrow('Speed',Gtk.SpinButton.new_with_range(1,10,1));speed.set_value(fx['tempo'])
        def movement(*_):fx.update(bewegung=motionc.get_active(),tempo=round(speed.get_value()));writefx()
        motionc.connect('changed',movement);speed.connect('value-changed',movement);gc=combo('Section',groups_fx);gc.set_active(0);stylec=combo('Digit fill',['Plain text','0123','٠١٢٣','Mixed']);fields=[fxrow(k,Gtk.SpinButton.new_with_range(lo,hi,1)) for k,lo,hi in [('Opacity (%)',1,100),('Digit spacing (px)',3,24),('Text size (%)',50,140),('Horizontal offset',-80,80),('Vertical offset',-60,60)]];fc=fxrow('Text color',WheelButton());fc.set_property('show-editor',True);busy=[False]
        def refreshfx(*_):
            busy[0]=True;v=fx['bereiche'][groups_fx[gc.get_active()]];stylec.set_active(v[0]);[w.set_value(a) for w,a in zip(fields,v[1:6])];rgb=Gdk.RGBA();rgb.parse(v[-1]);fc.set_rgba(rgb);busy[0]=False
        def changefx(*_):
            if busy[0]:return
            fx.setdefault('eigenfarbe',{})[groups_fx[gc.get_active()]]=True;c=fc.get_rgba();fx['bereiche'][groups_fx[gc.get_active()]]=[stylec.get_active(),*[round(w.get_value()) for w in fields],'#%02x%02x%02x'%tuple(round(v*255) for v in (c.red,c.green,c.blue))];writefx()
        gc.connect('changed',refreshfx);stylec.connect('changed',changefx);fc.connect('color-set',changefx);[w.connect('value-changed',changefx) for w in fields];refreshfx();fb.show_all()
        rb=Gtk.MenuButton(label=tr('Digit rain'));panel.pack_start(rb,False,False,0);rb.show();rp=Gtk.Popover.new(rb);rb.set_popover(rp);rr=box(True,5);pad(rr,15,10);rp.add(rr)
        rw=[]
        def rset(w,i,typ):
            val=w.get_active() if typ=='list' else round(w.get_value()) if typ=='num' else '#%02x%02x%02x'%tuple(round(v*255) for v in (w.get_rgba().red,w.get_rgba().green,w.get_rgba().blue));fx['regen'][i]=val;writefx()
        for i,(title,spec) in enumerate([('Rain numerals',['Off','0123','٠١٢٣','Mixed']),('Columns',(1,160)),('Fall speed',(1,15)),('Digit size (px)',(6,64)),('Rain opacity (%)',(1,100)),('Rain position X (%)',(0,100)),('Rain position Y (%)',(0,100)),('Rain coverage (%)',(10,100)),('Rain layer',['Behind the text','In front of the text']),('Rain color',None),('Trail length (digits)',(2,48))]):
            r=box(gap=12);rr.pack_start(r,False,False,0);r.pack_start(Gtk.Label(label=tr(title)),False,False,0);v=fx['regen'][i]
            if isinstance(spec,list):
                w=Gtk.ComboBoxText();[w.append_text(tr(k)) for k in spec];w.set_active(v);w.connect('changed',rset,i,'list')
            elif spec:
                w=Gtk.SpinButton.new_with_range(*spec,1);w.set_value(v);w.connect('value-changed',rset,i,'num')
            else:
                rgba=Gdk.RGBA();rgba.parse(v);w=WheelButton(rgba=rgba);w.set_property('show-editor',True);w.connect('color-set',rset,i,'color')
            rw.append(w);w.get_accessible().set_name(tr(title));r.pack_end(w,False,False,0)
        storm=Gtk.Button(label=tr('Center strong rain in front of the text'));storm.connect('clicked',lambda *_:([rw[i].set_value(v) for i,v in [(1,64),(2,5),(4,36),(5,50),(6,50),(7,82),(10,20)]],rw[8].set_active(1)));rr.pack_start(storm,False,False,0)
        edgebtn=Gtk.CheckButton(label=tr('Edge to edge · no rain margin'));edgebtn.set_active(fx.get('rain_edge',True));edgebtn.connect('toggled',lambda w:(fx.update(rain_edge=w.get_active()),writefx()));rr.pack_start(edgebtn,False,False,0);fps=Gtk.SpinButton.new_with_range(8,60,1);fps.set_value(fx.get('rain_fps',24));fps.get_accessible().set_name(tr('Animation FPS'));fps.connect('value-changed',lambda w:(fx.update(rain_fps=w.get_value_as_int()),writefx()));speedrow=box(gap=8);speedrow.pack_start(Gtk.Label(label=tr('Animation FPS')),False,False,0);speedrow.pack_end(fps,False,False,0);rr.pack_start(speedrow,False,False,0)
        controls.add_rain_controls(Gtk,Gdk,rr,fx,rw,edgebtn,fps,writefx)
        rr.show_all()
        def rainpaint(w,cr):
            if render_idle[0]:return False
            mode,cols,speed,size,alpha,xx,yy,area,front,color,trail=fx['regen'];
            if not mode or bool(front)!=(w==frontart):return False
            W=w.get_allocated_width();H=w.get_allocated_height();edge=fx.get('rain_edge',True);area=100 if edge else area;fw=W*area/100 if edge else max(1,(W-2*px(48))*area/100);fh=H*area/100 if edge else max(1,(H-110)*area/100);cr.save();cr.translate((W-fw)*xx/100,(H-fh)*yy/100);cr.rectangle(0,0,fw,fh);cr.clip();cr.select_font_face('DejaVu Sans Mono');cr.set_font_size(size);rgb=tuple(int(color[k:k+2],16)/255 for k in (1,3,5));now=art_time();
            for j in range(cols):
                head=(now*(11+speed*12)*(0.75+(j*19%37)/52)+j*113)%(fh+size*trail);x=(j+.3)*fw/cols
                for k in range(trail):
                    y=head-k*size*1.15
                    if not -size<y<fh+size:continue
                    d=str((j*17+k*7+int(now*speed/3))%10);tint=tuple(.65+.35*v for v in rgb) if k==0 else rgb;cr.set_source_rgba(*tint,(alpha/100)*(1-k/(trail+1))**1.4);cr.move_to(x,y);artglyph(cr,d.translate(EASTERN) if mode==2 or (mode==3 and (j+k)%2) else d)
            cr.restore();return False
        rainbase.connect('draw',lambda w,c:layer(w,c,rainpaint));frontart.connect_after('draw',lambda w,c:layer(w,c,rainpaint))
        from gi.repository import Gio
        import shlex,shutil,os,time
        launchpath=directory/'logo-launch.json';lc={'mode':0,'app':'','command':''};shape_sig=[None];last_launch=[0.0]
        def read_launch():
            try:
                v=json.loads(launchpath.read_text());assert v['mode'] in range(5) and isinstance(v['app'],str) and isinstance(v['command'],str);lc.update(v)
            except (ValueError,OSError,TypeError,KeyError,AssertionError):pass
        read_launch();apps=sorted([a for a in Gio.AppInfo.get_all() if a.should_show() and a.get_id()],key=lambda a:a.get_display_name().lower());launchmenu=Gtk.MenuButton(label=tr('Logo click action'));panel.pack_start(launchmenu,False,False,0);lp=Gtk.Popover.new(launchmenu);launchmenu.set_popover(lp);lb=box(True,8);pad(lb,14,12);lp.add(lb);which=Gtk.ComboBoxText();which.get_accessible().set_name(tr('When I click the logo'));[which.append_text(tr(k)) for k in ('Do nothing','Open a terminal','Open Hermes in a terminal','Open an installed app','Run an agent or program in a terminal')];which.set_active(lc['mode']);lb.pack_start(which,False,False,0);applist=Gtk.ComboBoxText();applist.get_accessible().set_name(tr('Installed app'));[applist.append(a.get_id(),a.get_display_name()) for a in apps];applist.set_active_id(lc['app']);lb.pack_start(applist,False,False,0);entry=Gtk.Entry();entry.set_placeholder_text(tr('Executable and arguments, e.g. hermes'));entry.set_text(lc['command']);lb.pack_start(entry,False,False,0);note=Gtk.Label();lb.pack_start(note,False,False,0);savebtn=Gtk.Button(label=tr('Save click action'));lb.pack_start(savebtn,False,False,0)
        def resolve(s):
            args=shlex.split(s);exe=shutil.which(args[0],path=str(Path.home()/'.local/bin')+':'+os.environ.get('PATH','')) if args else None
            if not exe:raise ValueError('Executable not found on this Beelink.')
            return [exe,*args[1:]]
        def save_action(*_):
            m=which.get_active();cmd=entry.get_text().strip();aid=applist.get_active_id() or ''
            try:
                if m==4:resolve(cmd)
                if m==3 and not aid:raise ValueError('Choose an installed app first.')
                lc.update(mode=m,command=cmd,app=aid);store(launchpath,lc);note.set_text(tr('Saved.'))
            except ValueError as err:note.set_text(str(err))
        def sensitivity(*_):applist.set_sensitive(which.get_active()==3);entry.set_sensitive(which.get_active()==4)
        which.connect('changed',sensitivity);savebtn.connect('clicked',save_action);sensitivity();lb.show_all()
        def open_target():
            if time.monotonic()-last_launch[0]<.65:return
            last_launch[0]=time.monotonic();m=lc['mode']
            try:
                if m==3:
                    target=Gio.DesktopAppInfo.new(lc['app']);target.launch([],None)
                elif m in (1,2,4):
                    args=[] if m==1 else ['-e',*resolve('hermes' if m==2 else lc['command'])];subprocess.Popen(['/usr/bin/alacritty',*args],cwd=Path.home(),start_new_session=True)
            except (OSError,ValueError,GLib.Error,AttributeError) as e:logging.warning('Launcher: %s',e)
        if wall and mode=='x11':GLib.timeout_add(500,restack_bspwm,win)
        suite_wheel=Path(__file__).resolve().parents[1]/'desktop-ui/foreground.py'
        suite_wall=wall and suite_wheel.is_file() and mode=='x11'
        pending=[0]
        region=[cairo.Region()]
        def shape():
            if not win.get_realized():return
            angle=(art_time()*fx['tempo']*.06)%(2*math.pi) if fx.get('animate_art',True) and fx['bewegung'] in (3,4) else 0;pxx,pyy,sz=geometry();sig=(tuple(art[:6]),lc['mode'],round(angle,1),pxx,pyy,sz)
            if sig==shape_sig[0]:return
            shape_sig[0]=sig;mask=cairo.ImageSurface(cairo.FORMAT_A1,geo.width,geo.height);cc=cairo.Context(mask)
            if art[0] and art[4] and lc['mode']:
                size=sz;cc.translate(pxx,pyy);cc.rotate(angle);cc.translate(-size/2,-size/2);cc.scale(size,size);arch_outline(cc);cc.set_source_rgb(1,1,1);cc.fill()
            region[0]=Gdk.cairo_region_create_from_surface(mask)
            if wall and mode=='x11':win.get_window().set_pass_through(False);win.get_window().input_shape_combine_region(cairo.Region(cairo.RectangleInt(0,0,geo.width,geo.height)) if suite_wall else region[0],0,0)
        clicks=Gtk.GestureMultiPress.new(win);clicks.set_button(1);clicks.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        def logo_press(g,n,x,y):
            if suite_wall:return
            if not lc['mode'] or drag.get_propagation_phase()!=Gtk.PropagationPhase.NONE or not region[0].contains_point(int(x),int(y)):return
            if not wall:
                obj=Gtk.get_event_widget(Gtk.get_current_event()) if Gtk.get_current_event() else None
                while obj is not None:
                    if isinstance(obj,(Gtk.Button,Gtk.Popover,Gtk.Expander,Gtk.Entry)):return
                    obj=obj.get_parent()
            g.set_state(Gtk.EventSequenceState.CLAIMED);open_target()
        clicks.connect('pressed',logo_press)
        win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK)
        if wall:
            def wall_click(w,e):
                if suite_wall:
                    import socket,os
                    def close_rad():
                        try:
                            with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as sock:sock.sendto(b'close',str(Path(os.environ['XDG_RUNTIME_DIR'])/'dm-wheel.sock'))
                        except OSError:pass
                    def launch_rad():pending[0]=0;subprocess.Popen([sys.executable,'-B',str(suite_wheel),'wheel']);return False
                    if e.button==1:
                        if fx.get('left_wheel'):launch_rad()
                        else:close_rad()
                        return True
                    if e.button==3 and e.type==Gdk.EventType.BUTTON_PRESS:
                        if pending[0]:GLib.source_remove(pending[0])
                        pending[0]=GLib.timeout_add(Gtk.Settings.get_default().get_property('gtk-double-click-time')+25,launch_rad);return True
                    if e.button!=3 or e.type!=Gdk.EventType.DOUBLE_BUTTON_PRESS:return False
                    if pending[0]:GLib.source_remove(pending[0]);pending[0]=0
                    close_rad()
                elif e.button==1:open_target();return True
                if e.button!=3:return False
                menu=Gtk.Menu();toggle_motion=Gtk.CheckMenuItem(label=tr('Animate artwork'));readfx();toggle_motion.set_active(fx.get('animate_art',True));toggle_motion.connect('toggled',lambda item:(readfx(),fx.update(animate_art=item.get_active()),writefx()));menu.append(toggle_motion)
                item=Gtk.MenuItem(label=tr('Display & power'));item.connect('activate',power_dialog);menu.append(item)
                def change(**values):readfx();fx.update(values);writefx()
                if suite_wall:
                    direct=Gtk.CheckMenuItem(label='Linksklick öffnet das Rad');direct.set_active(bool(fx.get('left_wheel')));direct.connect('toggled',lambda b:change(left_wheel=b.get_active()));menu.append(direct)
                speedmenu=Gtk.Menu();entry=Gtk.MenuItem(label=tr('Wave speed'));entry.set_submenu(speedmenu);menu.append(entry)
                for label,rate in [('Slow',20),('Normal',40),('Fast',75),('Very fast',120),('Maximum',180)]:
                    opt=Gtk.MenuItem(label=tr(label));opt.connect('activate',lambda _,rate=rate:change(wave_speed=rate));speedmenu.append(opt)
                lightmenu=Gtk.Menu();light=Gtk.MenuItem(label=tr('Logo brightness'));light.set_submenu(lightmenu);menu.append(light)
                for value in (25,50,75,100,125,150,200):
                    item=Gtk.MenuItem(label=tr(f'{value}%'));item.connect('activate',lambda _,v=value:change(logo_brightness=v));lightmenu.append(item)
                economy=Gtk.CheckMenuItem(label=tr('CPU saver · logo and rain'));economy.set_active(fx.get('cpu_saver',False));economy.connect('toggled',lambda btn:change(cpu_saver=btn.get_active()));menu.append(economy);w._logo_menu=menu;menu.show_all();menu.popup_at_pointer(e);return True
            win.connect('button-press-event',wall_click)
        def frames():
            if render_idle[0]:
                frametimer[0]=0
                return False
            shape()
            if fx['regen'][0] or (fx.get('animate_art',True) and (fx['bewegung'] or fx.get('logo_pulse') or fx.get('bounce'))):win.queue_draw()
            frametimer[0]=GLib.timeout_add(frame_ms(animation_fps(fx)),frames);return False
        frametimer=[GLib.timeout_add(frame_ms(animation_fps(fx)),frames)]
        paints=Gtk.Button(label=tr('Colors and Desert Style'));panel.pack_start(paints,False,False,0);panel.reorder_child(paints,0)
        def color_page(*_):
            pop.popdown();dialog=Gtk.Dialog(title=tr('Colors and Desert Style'),transient_for=win,modal=True);dialog.add_button(tr('Done'),Gtk.ResponseType.CLOSE);dialog.set_default_size(620,650);content=dialog.get_content_area();pad(content,18,12);content.pack_start(Gtk.Label(label=tr('Select a color to see it on the board immediately.'),xalign=0),False,False,6);grid=Gtk.Grid(column_spacing=12,row_spacing=8);content.pack_start(grid,True,True,6)
            def change(b,key):
                c=b.get_rgba();v='#%02x%02x%02x'%tuple(round(x*255) for x in (c.red,c.green,c.blue))
                if key=='Arch logo':art[7]=v;store(artpath,art);artwidgets[7].set_rgba(c)
                elif key=='Digit rain':fx['regen'][9]=v;rw[9].set_rgba(c);writefx()
                else:
                    palette[key]=v;store(palpath,palette);palcss()
                    if key=='Next prayer time':fx['next_color']=v;writefx()
                    if key in groups_fx:fx['bereiche'][key][6]=v;writefx();refreshfx()
                win.queue_draw()
            for i,(key,v) in enumerate([*palette.items(),('Arch logo',art[7]),('Digit rain',fx['regen'][9])]):
                grid.attach(Gtk.Label(label=tr(key),xalign=0),2*(i//7),i%7,1,1);c=Gdk.RGBA();c.parse(v);button=WheelButton(rgba=c);button.set_property('show-editor',True);button.set_title(tr(key+' – choose a color'));button.get_accessible().set_name(tr('Color: '+key));button.connect('color-set',change,key);grid.attach(button,2*(i//7)+1,i%7,1,1)
            fillbar=box(gap=8);content.pack_start(fillbar,False,False,8);fillbar.pack_start(Gtk.Label(label=tr('Fill all text with:')),False,False,0)
            def fillall(mode):
                for g in groups_fx:fx['bereiche'][g][0]=mode
                writefx();refreshfx()
            for m,lab in enumerate(['Plain text','0123','٠١٢٣','Mixed']):
                bb=Gtk.Button(label=tr(lab));bb.get_accessible().set_name(tr('All sections: '+lab));bb.connect('clicked',lambda _,v=m:fillall(v));fillbar.pack_start(bb,False,False,0)
            bar=box(gap=12);content.pack_start(bar,False,False,8);save=Gtk.Button(label=tr('Save as Desert Style'));load=Gtk.Button(label=tr('Load Desert Style'));bar.pack_start(save,True,True,0);bar.pack_start(load,True,True,0);msg=Gtk.Label(xalign=0);content.pack_start(msg,False,False,0)
            def save_style(*_):store(preset,{'farben':palette,'logo':art,'kunst':fx,'anzeige':opts});msg.set_text(tr('Desert Style saved.'))
            def load_style(*_):
                d=json.loads(preset.read_text());store(palpath,d['farben']);store(artpath,d['logo']);store(fxpath,d['kunst']);store(path,d['anzeige']);dialog.destroy();app.hold();win.destroy();app.activate();app.release()
            library=directory/'named-styles.json';styles=json.loads(library.read_text()) if library.exists() else {};named=Gtk.ComboBoxText.new_with_entry();named.get_child().set_placeholder_text('Choose or type a style name');[named.append_text(k) for k in sorted(styles)];content.pack_start(named,False,False,0);actions=box(gap=6);content.pack_start(actions,False,False,0)
            def named_action(_,saving):
                name=named.get_child().get_text().strip()
                if not name:msg.set_text(tr('Enter a style name.'));return
                if saving:
                    fresh=name not in styles;styles[name]={'farben':palette,'logo':art,'kunst':fx,'anzeige':opts};store(library,styles);styles.update(json.loads(library.read_text()));
                    if fresh:named.append_text(name)
                    msg.set_text(tr('Saved: ')+name)
                elif name in styles:
                    d=styles[name];store(palpath,d['farben']);store(artpath,d['logo']);store(fxpath,d['kunst']);store(path,d['anzeige']);dialog.destroy();app.hold();win.destroy();app.activate();app.release()
                else:msg.set_text(tr('Choose a saved style.'))
            for text,saving in [('Save named style',True),('Load named style',False)]:
                btn=Gtk.Button(label=tr(text));btn.connect('clicked',named_action,saving);actions.pack_start(btn,True,True,0)
            save.connect('clicked',save_style);load.set_sensitive(preset.exists());load.connect('clicked',load_style);dialog.connect('response',lambda *_:dialog.destroy());dialog.show_all();dialog.present()
        paints.connect('clicked',color_page)
        divrow=box(gap=6);divrow.pack_start(Gtk.Label(label=tr('Divider length (0 = off)')),False,False,0);divlen=Gtk.SpinButton.new_with_range(0,100,1);divlen.set_value(fx.get('striche',35));divlen.get_accessible().set_name(tr('Divider length'));divlen.connect('value-changed',lambda v:(fx.update(striche=round(v.get_value())),writefx()));divrow.pack_end(divlen,False,False,0);panel.pack_start(divrow,False,False,0)
        scombo=Gtk.ComboBoxText();scombo.get_accessible().set_name(tr('Seconds learning card'));[scombo.append_text(tr(t)) for t in ('Off','Highlight','Reveal answer','Highlight and reveal')];scombo.set_active(fx.get('second_card',1));scombo.connect('changed',lambda w:(fx.update(second_card=w.get_active()),writefx()));panel.pack_start(Gtk.Label(label=tr('Seconds learning card')),False,False,0);panel.pack_start(scombo,False,False,0)
        def boundary_picker():
            widget=Gtk.ComboBoxText();widget.get_accessible().set_name(tr('Card at tens boundaries'))
            for key,label in zip(controls.BOUNDARIES,('0 · historical','10','Alternate 10 and 0')):widget.append(key,tr(label))
            widget.set_active_id(fx.get('card_boundary','zero'));return widget
        boundary_label=Gtk.Label(label=tr('Card at tens boundaries'));boundary_setting=boundary_picker();boundary_setting.connect('changed',lambda w:(fx.update(card_boundary=w.get_active_id()),writefx()));panel.pack_start(boundary_label,False,False,0);panel.pack_start(boundary_setting,False,False,0)
        below=Gtk.CheckButton(label=tr('Keep card digit still · show answer underneath'));below.set_active(fx.get('card_below',True));below.connect('toggled',lambda w:(fx.update(card_below=w.get_active()),writefx()));panel.pack_start(below,False,False,0)
        texture=Gtk.ComboBoxText();texture.get_accessible().set_name(tr('Seconds card lettering'));[texture.append_text(tr(t)) for t in ('Use individual styles','Digit fill on active card only','Active card plain · other digits in code','Digit fill on all card digits')];texture.set_active(fx.get('card_texture',0));texture.connect('changed',lambda w:(fx.update(card_texture=w.get_active()),writefx()));panel.pack_start(Gtk.Label(label=tr('Seconds card lettering')),False,False,0);panel.pack_start(texture,False,False,0)
        accents=Gtk.CheckButton(label=tr('Match clock and countdown to the next prayer'));accents.set_active(fx.get('prayer_accents',False));accents.connect('toggled',lambda w:(fx.update(prayer_accents=w.get_active()),writefx()));panel.pack_start(accents,False,False,0)
        scope=Gtk.ComboBoxText();scopes=('plain','all','numbers');[scope.append_text(tr(s)) for s in ('Plain text everywhere','Digit fill everywhere','Digit fill on numbers only')];scope.set_active(scopes.index(fx.get('board_scope','plain')));scope.get_accessible().set_name(tr('Board lettering'));panel.pack_start(Gtk.Label(label=tr('Board lettering · Arch logo stays separate')),False,False,0);panel.pack_start(scope,False,False,0);applyscope=Gtk.Button(label=tr('Apply board lettering'));applyscope.connect('clicked',lambda *_:(board_fill(fx,scopes[scope.get_active()]),writefx()));panel.pack_start(applyscope,False,False,0)
        nums=Gtk.ComboBoxText();nums.get_accessible().set_name(tr('Board numerals'));[nums.append_text(tr(v)) for v in ('Choose separately','Arabic-Indic · ٠١٢٣','Western · 0123')];nums.set_active(fx.get('system',0));panel.pack_start(Gtk.Label(label=tr('Board numerals')),False,False,0);panel.pack_start(nums,False,False,0)
        def numchange(w):
            fx['system']=w.get_active();writefx();update()
        nums.connect('changed',numchange)
        def sysnum(val):return val.translate(EASTERN) if fx.get('system',0)==1 else val
        edit=Gtk.Button(label=tr('Edit today’s prayer times'));panel.pack_start(edit,False,False,0)
        def edittimes(*_):
            import data
            pop.popdown();day=datetime.now(data.ZONE).date().isoformat();days,_dates=data.cached(data.CACHE.stat().st_mtime_ns);base=days[day];current=data.with_edits(days)[day];dlg=Gtk.Dialog(title=tr('Local prayer times'),transient_for=win,modal=True);dlg.add_button(tr('Cancel'),Gtk.ResponseType.CANCEL);dlg.add_button(tr('Use calendar times'),1);dlg.add_button(tr('Save for this date'),2);area=dlg.get_content_area();pad(area,14,12);area.pack_start(Gtk.Label(label=short_date(day)+tr(' · Cairo local time')),False,False,5);inputs={};msg=Gtk.Label();area.pack_end(msg,False,False,4)
            for k in data.NAMES:
                row=box(gap=10);area.pack_start(row,False,False,2);row.pack_start(Gtk.Label(label=ui.prayer_name(k)),False,False,0);e=Gtk.Entry();e.set_width_chars(5);e.set_text(datetime.fromisoformat(current[k]).astimezone(data.ZONE).strftime('%H:%M'));row.pack_end(e,False,False,0);inputs[k]=e
            def respond(_,code):
                if code not in (1,2):dlg.destroy();return
                try:
                    saved=json.loads(data.EDITFILE.read_text()) if data.EDITFILE.exists() else {};changed={k:e.get_text().strip() for k,e in inputs.items() if e.get_text().strip()!=datetime.fromisoformat(base[k]).astimezone(data.ZONE).strftime('%H:%M')};saved.pop(day,None)
                    if code==2 and changed:data.edited_day(day,base,changed);saved[day]=changed
                    store(data.EDITFILE,saved);update();dlg.destroy()
                except (ValueError,OSError) as err:msg.set_text(str(err))
            dlg.connect('response',respond);dlg.show_all()
        edit.connect('clicked',edittimes)
        reset=Gtk.Button(label=tr('Reset to default appearance'))
        def reset_appearance(*_):
            pop.popdown();dlg=Gtk.MessageDialog(transient_for=win,modal=True,message_type=Gtk.MessageType.QUESTION,text=tr('Reset to default appearance'))
            dlg.set_title(tr('Reset to default appearance'));dlg.format_secondary_text(tr('Restore the board colors, artwork, lettering, layout and learning cards? Saved styles, location, prayer times, cache, launch actions and display power settings will be kept.'))
            dlg.add_buttons(tr('Cancel'),Gtk.ResponseType.CANCEL,tr('Reset to default appearance'),Gtk.ResponseType.OK);dlg.set_default_response(Gtk.ResponseType.CANCEL)
            def finish(_,response):
                if response!=Gtk.ResponseType.OK:dlg.destroy();return
                appearance.reset(directory);dlg.destroy();app.hold()
                # Activation installs a new GDK event handler; never replace the active
                # handler while dispatching the dialog's actual mouse/keyboard event.
                def reopen():
                    try:win.destroy();app.activate()
                    finally:app.release()
                    return False
                GLib.idle_add(reopen)
            dlg.connect('response',finish);dlg.show_all()
        reset.connect('clicked',reset_appearance)
        ep=Gtk.Popover.new(eventbtn);eventbtn.set_popover(ep);elist=box(True,6);pad(elist,14,12);scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);scroll.set_min_content_height(px(515));scroll.set_min_content_width(px(540));scroll.add(elist);ep.add(scroll);scroll.show_all();lastdate=[None];eventbtn.get_accessible().set_name(tr('Islamic calendar'))
        def eventrow(n,when,ds):
            import html
            w=Gtk.Label(xalign=0);w.set_markup('<span size="large"><b>'+html.escape(n)+'</b>   ·   '+html.escape(when)+'</span>\n'+html.escape(ds));return w
        def calendar(iso):
            key=(iso,fx.get('system',0))
            if not iso or lastdate[0]==key:return
            lastdate[0]=key
            for w in elist.get_children():w.destroy()
            try:items=[(tr(n),tr(when),ds) for n,when,ds in events(iso)]
            except (OSError,ValueError,subprocess.SubprocessError):items=[]
            eventbtn.set_label(sysnum('≈ '+items[0][0]+' · '+items[0][1]+' ▾') if items else tr('Calendar unavailable'));elist.pack_start(Gtk.Label(label=tr('Umm al-Qura estimate · local dates in Cairo may differ')),False,False,0)
            for n,when,ds in items:elist.pack_start(eventrow(sysnum(n),sysnum(when),sysnum(ds)),False,False,0)
            elist.show_all()
        body=box(gap=49);root.pack_start(body,True,True,0);left=box(True);right=box(True);left.set_size_request(px(750),-1);left.set_hexpand(False);right.set_hexpand(True);body.pack_start(left,False,False,0);body.pack_start(right,True,True,0)
        def labelpart(parent,cls,text=''):
            w=lbl(cls,text,0);parent.pack_start(w,False,False,0);return w
        def spacer(parent,n):
            w=Gtk.Box();w.set_size_request(-1,px(n));parent.pack_start(w,False,False,0)
        inkdraw=ink
        class Digits(Gtk.DrawingArea):
            def __init__(self,eastern,countdown):
                super().__init__();self.eastern=eastern;self.countdown=countdown;tag(self,'Time left' if countdown else 'Local time','digits');self.value='';self.set_direction(Gtk.TextDirection.LTR);self.set_hexpand(True);self.set_size_request(-1,px(128 if countdown else 197));self.set_valign(Gtk.Align.CENTER)
                self.layout_=self.create_pango_layout('');self.layout_.set_auto_dir(False);fd=Pango.FontDescription.from_string('Amiri Bold' if eastern else 'DejaVu Sans Condensed Bold');fd.set_absolute_size(120*Pango.SCALE);self.layout_.set_font_description(fd)
                refs=[]
                for example in ('88:88:88','01:23:45','67:89:10','10:10:10'):
                    self.layout_.set_text(example.translate(EASTERN) if eastern else example,-1);refs.append(self.layout_.get_pixel_extents()[0])
                    if not countdown:self.layout_.set_text((example[:5]).translate(EASTERN) if eastern else example[:5],-1);refs.append(self.layout_.get_pixel_extents()[0])
                self.ref_y=min(a.y for a in refs);self.ref_h=max(a.y+a.height for a in refs)-self.ref_y;self.ref_w=max(a.width for a in refs);self.connect('draw',self.paint)
                self.short_w=max(a.width for a in refs[1::2]) if not countdown else self.ref_w
            def get_text(self):return self.value
            def set_text(self,v):
                self.value=v;self.get_accessible().set_name(tr(v));self.queue_draw()
            def paint(self,w,cr):
                if not self.value:return False
                self.layout_.set_text(self.value,-1);ink,_=self.layout_.get_pixel_extents();W=w.get_allocated_width();H=w.get_allocated_height();target_h=min(H-px(8),px((228 if getattr(self,'single',False) else 133) if self.countdown else 118));target_w=min(W-px(10),px(710 if self.countdown else 665));prefs=readprefs['left' if self.countdown else 'clock'];ref_w=self.short_w if not self.countdown and not prefs['seconds'] else self.ref_w;sx=target_w/max(1,ref_w,ink.width);sy=target_h/max(1,self.ref_h)
                if W<=px(12) or H<=px(8):return False
                if prefs['gap'] or not prefs['hm'] or not prefs['ms'] or prefs['scale']!=100:
                    signature=(self.value,tuple(prefs.items()))
                    if getattr(self,'run_signature',None)!=signature:
                        self.runs,self.run_width=readout.runs(self.layout_,self.value,prefs);self.run_signature=signature
                    extents=[(lay.get_pixel_extents()[0],y) for lay,x,y in self.runs];top=min([self.ref_y]+[r.y+y for r,y in extents]);bottom=max([self.ref_y+self.ref_h]+[r.y+r.height+y for r,y in extents]);height=bottom-top
                    sx=target_w/max(1,ref_w,self.run_width);sy=target_h/max(1,height)
                    if not self.countdown:sx=sy=min(sx,sy)
                    cr.set_source_rgb(*rgbhex(palette['Time left' if self.countdown else 'Local time']));cr.translate((W-self.run_width*sx)/2,(H-height*sy)/2);cr.scale(sx,sy)
                    for lay,x,y in self.runs:
                        cr.save();cr.move_to(x,y-top);inkdraw(cr,lay,'Time left' if self.countdown else 'Local time',parts[self][0]);cr.restore()
                    return False
                if not self.countdown:
                    sx=sy=min((W-px(12))/max(1,ref_w,ink.width),(H-px(8))/max(1,self.ref_h));target_w=ink.width*sx;target_h=self.ref_h*sy
                cr.set_source_rgb(*rgbhex(palette['Time left' if self.countdown else 'Local time']));cr.translate((W-target_w)/2,(H-target_h)/2);cr.scale(sx,sy);cr.move_to(-ink.x,-self.ref_y);inkdraw(cr,self.layout_,'Time left' if self.countdown else 'Local time',parts[self][0]);return False
        def switch(child,key,fn):
            btn=style(Gtk.Button(),'switch');btn.set_relief(Gtk.ReliefStyle.NONE);btn.get_accessible().set_name(tr(key));btn.set_tooltip_text(tr('Switch numerals: 123 ↔ ١٢٣'));btn.add(child);btn.connect('clicked',fn);return btn
        def pair(parent,countdown):
            a,b=Digits(False,countdown),Digits(True,countdown)
            if countdown:
                group=box(True);group.pack_start(a,False,False,0);group.pack_start(b,False,False,0);btn=switch(group,'Countdown: switch display',lambda _:combos[2].set_active(0 if opts[2] in (2,3) else 2));btn.set_tooltip_text(tr('Both displays or Arabic-Indic only'));parent.pack_start(btn,False,False,0)
            else:
                st=Gtk.Stack();st.add_named(a,'normal');st.add_named(b,'arabisch');st.set_visible_child_name('normal');parent.pack_start(switch(st,'Clock: switch numerals',lambda _:st.set_visible_child_name('arabisch' if st.get_visible_child_name()=='normal' else 'normal')),False,False,0)
            return a,b
        left.set_valign(Gtk.Align.CENTER)
        heads={}
        def group_title(en,ar):
            heading=box(gap=16);style(heading,'remaining' if en=='Left' else 'current');heading.set_halign(Gtk.Align.CENTER);left.pack_start(heading,False,False,0);heads['left' if en=='Left' else 'clock']=(lbl('time-title',en),lbl('time-title-ar',ar));[heading.pack_start(child,False,False,0) for child in heads['left' if en=='Left' else 'clock']]
        group_title('Left','الْمُتَبَقِّي');count,count_ar=pair(left,True);spacer(left,10);left.pack_start(line(),False,False,0);spacer(left,6);group_title('Time','الْوَقْت');clock,clock_ar=pair(left,False)
        stack=Gtk.Stack();stack.set_homogeneous(False);right.pack_start(stack,True,True,0);rows=box(True,0,equal=True);stack.add_named(rows,'times');stack.add_named(lbl('info','No confirmed times for today.'),'empty');entries=[]
        def sun(w,cr):
            x,y=w.get_allocated_width()/2,w.get_allocated_height()/2;r=px(7);cr.set_source_rgb(*rgbhex(palette['Sun icon']));cr.set_line_width(px(2));cr.arc(x,y,r,0,2*math.pi);cr.stroke()
            for i in range(8):
                theta=i*math.pi/4;u,v=math.cos(theta),math.sin(theta);cr.move_to(x+u*(r+px(3)),y+v*(r+px(3)));cr.line_to(x+u*(r+px(8)),y+v*(r+px(8)));cr.stroke()
            return False
        class PrayerDigits(Gtk.DrawingArea):
            def __init__(self):
                super().__init__();self.value='';self.eastern=False;self.connect('draw',self.draw_time)
            def get_text(self):return self.value
            def set_text(self,v):self.value=v;self.get_accessible().set_name(tr(v));self.queue_draw()
            def draw_time(self,w,cr):
                if not self.value:return False
                lay=self.create_pango_layout(self.value);lay.set_auto_dir(False);fd=Pango.FontDescription.from_string('Amiri Bold' if self.eastern else 'DejaVu Sans Condensed Bold');fd.set_absolute_size(96*Pango.SCALE);lay.set_font_description(fd);ink=lay.get_pixel_extents()[0];W=self.get_allocated_width();H=self.get_allocated_height();a=min((W-px(18))/max(1,ink.width),px(79)/max(1,ink.height));cr.set_source_rgb(*rgbhex(palette['Next prayer time' if self.get_parent().get_parent().get_style_context().has_class('on') else 'Prayer times']));cr.translate((W-a*ink.width)/2,(H-a*ink.height)/2);cr.scale(a,a);cr.move_to(-ink.x,-ink.y);inkdraw(cr,lay,'Prayer times',parts[self][0]);return False
        def divider(row,cr):
            frac=fx.get('striche',35)/100
            if frac>0:
                W=row.get_allocated_width();H=row.get_allocated_height();cr.set_source_rgb(*rgbhex(palette['Dividers']));cr.set_line_width(1);cr.move_to(W*(1-frac),H-1);cr.line_to(W,H-1);cr.stroke()
            return False
        for i in range(7):
            row=style(box(gap=10),'slot');row.connect_after('draw',divider);name=lbl('pname',align=0);arabic=lbl('arabname');val=PrayerDigits();tag(val,'Prayer times','prayer-time',['Imsak','Fajr','Sunrise','Dhuhr','Asr','Maghrib','Isha'][i]+' time');val.set_size_request(px(315),px(100));val.eastern=False
            def flip(_,t=val):
                
                if fx.get('system') or opts[0]:t.invert=not getattr(t,'invert',False)
                else:t.manual=not t.eastern
                ctx=t.get_style_context();(ctx.add_class if t.eastern else ctx.remove_class)('easttime');update()
            row.timebutton=switch(val,f'Prayer time {i+1}: switch numerals',flip);row.pack_start(row.timebutton,False,False,0);name.set_margin_start(px(45));row.pack_start(name,False,False,0)
            row.eng=False;row.translation=lbl('arabname');row.wordbutton=switch(row.translation,f'Name {i+1}: Arabic or transliteration',lambda _,r=row:(setattr(r,'eng',not r.eng),update()));row.wordbutton.set_tooltip_text(tr('Arabic / Transliteration'));row.pack_end(row.wordbutton,False,False,0)
            arabic.set_margin_end(px(8));row.pack_end(arabic,False,False,0);rows.pack_start(row,True,True,0);entries.append((row,name,arabic,val))
        exp=Gtk.Expander();caption=lbl('legend-head','');exp.set_label_widget(caption);exp.get_accessible().set_name(tr('الْأَرْقَام'));exp.connect('notify::expanded',lambda w,_:caption.set_text('' if w.get_expanded() else 'الْأَرْقَام'));exp.set_expanded(True);root.pack_end(exp,False,False,0)
        strip=box(equal=True);exp.add(strip)
        for i,word in enumerate('ṣifr wāḥid ithnān thalātha arbaʿa khamsa sitta sabʿa thamāniya tisʿa ʿashara'.split()):
            digits=str(i).translate(EASTERN);st=Gtk.Stack();st.set_homogeneous(True);solo=lbl('quiz-big',digits);idle=box(True);idle.set_valign(Gtk.Align.CENTER);idle.pack_start(solo,False,False,0);st.add_named(idle,'quiz');answer=box(True);answer.set_valign(Gtk.Align.CENTER);opened=lbl('quiz-big-open',digits);style(opened,'quiz-big');answer.pack_start(opened,False,False,0);answer.pack_start(lbl('legend-word',word),False,False,0);answer.pack_start(lbl('quiz-small',str(i)),False,False,0);st.add_named(answer,'answer');st.set_visible_child_name('quiz');card=switch(st,f'Number card {i}',lambda _,k=st:k.set_visible_child_name('answer' if k.get_visible_child_name()=='quiz' else 'quiz'));card.set_tooltip_text(tr('Reveal pronunciation and number'));strip.pack_start(card,True,True,0)
        def apply():
            mode=opts[2];g=count.get_parent();g.reorder_child(count,0 if mode==1 else 1);count.set_visible(mode!=2);count_ar.set_visible(mode!=3)
            for item in (count,count_ar):item.single=mode>=2;item.set_size_request(-1,px(265 if mode>=2 else 140));item.queue_draw()
            for row,n,a,t in entries:
                n.set_visible(opts[1]!=2);a.set_visible(opts[1]!=3);row.set_child_packing(n,False,False,0,Gtk.PackType.END if opts[1]==1 else Gtk.PackType.START);row.set_child_packing(a,False,False,0,Gtk.PackType.START if opts[1]==1 else Gtk.PackType.END);row.reorder_child(a,1 if opts[1]==1 else -1);ctx=row.get_style_context();(ctx.add_class if opts[1] in (2,3) else ctx.remove_class)('solo')
                far=opts[1]==4;row.wordbutton.set_visible(far);row.set_child_packing(row.timebutton,False,False,0,Gtk.PackType.END if far else Gtk.PackType.START);row.reorder_child(row.timebutton,0);row.reorder_child(row.wordbutton,1)
                if hasattr(row,'sun_icon'):
                    row.set_child_packing(row.sun_icon,False,False,0,Gtk.PackType.END if far else Gtk.PackType.START);row.reorder_child(row.sun_icon,2)
                if far:n.hide();a.hide()
        shared=path.with_name('spiegel.json');cardst=[c.get_child() for c in strip.get_children()];clk=clock.get_parent();last=[None]
        def sync():
            if not wall:
                state=[clk.get_visible_child_name(),exp.get_expanded(),[getattr(t,'manual',False) for _,_,_,t in entries],[c.get_visible_child_name() for c in cardst],[row.eng for row,_,_,_ in entries],[getattr(v,'invert',False) for _,_,_,v in entries]]
                if state!=last[0]:
                    shared.parent.mkdir(exist_ok=True,parents=True);tmp=shared.with_suffix('.part');tmp.write_text(json.dumps(state));tmp.replace(shared);last[0]=state
            else:
                try:
                    modes=json.loads(path.read_text());assert len(modes)==3 and all(type(v) is int and 0<=v<len(g[1]) for v,g in zip(modes,groups))
                    if modes!=opts:opts[:]=modes;apply()
                except (OSError,ValueError,AssertionError,TypeError):pass
                try:
                    state=json.loads(shared.read_text());clk.set_visible_child_name(state[0]);exp.set_expanded(state[1]);
                    for entry,m in zip(entries,state[2]):entry[3].manual=m
                    for item,m in zip(entries,state[5] if len(state)>5 else []):item[3].invert=m
                    for item,m in zip(entries,state[4] if len(state)>4 else []):item[0].eng=m
                    for c,m in zip(cardst,state[3]):c.set_visible_child_name(m)
                except (OSError,ValueError,TypeError,IndexError):pass
        auto_card=[None,None]
        def update():
            if wall:
                power.clear(); power.update(read_power())
                fresh=readout.read(readout_path,profile['readouts.json'])
                if fresh!=readprefs:readprefs.update(fresh);win.queue_draw()
            new = controls.idle_state(power, time.monotonic()-last_input[0])
            transition = tuple(render_idle) != new
            if transition:
                if new[0] and not render_idle[0]:frozen[0]=time.monotonic()
                render_idle[:] = new
                exp.set_visible(not render_idle[0]); shape(); win.queue_draw()
                if not render_idle[0] and not frametimer[0]: frames()
            if render_idle[0] and not transition and getattr(win, '_quiet_minute', None) == int(time.time()//60):
                return True
            win._quiet_minute = int(time.time()//60)
            prev,prior=auto_card
            if prev is not None and cardst[prev].get_visible_child_name()=='answer':cardst[prev].set_visible_child_name(prior)
            auto_card[:]=[None,None];sync()
            if wall:
                oldfx=json.dumps(fx);readfx();
                if oldfx!=json.dumps(fx):win.queue_draw()
                read_launch();readpal();prevart=art.copy();loadart()
                if art!=prevart:baseart.queue_draw();frontart.queue_draw()
            try:snap=source();page=present(snap);leftphase[0]=page.phase;urgent[0]=last_ten(snap.get("remaining"))
            except Exception:snap={};page=unavailable()
            system=fx.get('system',0)
            if getattr(clk,'last_system',None)!=system:
                clk.last_system=system;apply()
                if system:clk.set_visible_child_name('arabisch' if system==1 else 'normal');count.set_visible(system==2);count_ar.set_visible(system==1)
            if system:count.set_visible(system==2);count_ar.set_visible(system==1)
            countdown = readout.value(page.countdown,readprefs['left'],render_idle[0]);clock_value=readout.value(page.clock,readprefs['clock'],render_idle[0])
            for name,children in heads.items():
                for child,text in zip(children,readout.heading(name,readprefs[name]['heading'],tr('Left' if name=='left' else 'Time'))):put(child,text);child.set_visible(bool(text))
            calendar(snap.get('date'));put(clock,clock_value);put(clock_ar,clock_value.translate(EASTERN));put(count,countdown);put(count_ar,countdown.translate(EASTERN));put(date_label,sysnum(short_date(snap['date']) if snap.get('date') else tr(page.date)));put(hijri,sysnum(snap.get('hijri','')))
            put(citylabel,tr('Location'));sec=controls.card_index(snap['remaining'] if isinstance(snap.get('remaining'),int) else int(snap.get('clock','00:00:00')[-2:]),fx.get('card_boundary','zero'));action=0 if render_idle[0] else fx.get('second_card',1);card_second[0]=sec if action else -1
            if not render_idle[0]:strip.queue_draw()
            for j,c in enumerate(cardst):
                c.set_margin_top(0);c.set_margin_bottom(0)
                ctx=c.get_parent().get_style_context();(ctx.add_class if j==sec and action in (1,3) else ctx.remove_class)('second-hit')
            if action in (2,3):auto_card[:]=[sec,cardst[sec].get_visible_child_name()];cardst[sec].set_visible_child_name('answer')
            stack.set_visible_child_name('times' if len(page.rows)==7 else 'empty')
            accent_index[0]=next((i for i,(name,tm) in enumerate(page.rows) if name==snap.get('next_label')),0)
            oldkeys=set(activekeys);activekeys.clear()
            if isinstance(page.active,int) and 0<=page.active<len(entries):
                r,nm,ar,tmw=entries[page.active];activekeys.update(parts[obj][0] for obj in (nm,ar,r.translation,tmw))
            if oldkeys!=activekeys:win.queue_draw()
            for i,((row,n,a,t),(name,tm)) in enumerate(zip(entries,page.rows)):
                switchtoken=(fx.get('name_language',1),i==page.active);
                if getattr(row,'switchtoken',switchtoken)!=switchtoken:row.eng=False
                row.switchtoken=switchtoken
                put(row.translation,(PRAYER_LATIN.get(name,name) if (bool(row.eng) if fx.get('keep_arabic',{}).get(str(i)) else english_prayer_name(fx.get('name_language',1),i==page.active,row.eng)) else AR_NAMES.get(name,'')));put(n,PRAYER_LATIN.get(name,name));put(a,AR_NAMES.get(name,''));t.manual=getattr(t,'manual',False);token=(system,opts[0],snap.get('next_date'),snap.get('next_label'));
                if getattr(t,'token',token)!=token:t.invert=False
                t.token=token;t.eastern=(system==1 if system else automatic(opts[0],t.manual,i==page.active))^bool((system or opts[0]) and getattr(t,'invert',False));put(t,tm.translate(EASTERN) if t.eastern else tm);ctx=row.get_style_context();(ctx.add_class if i==page.active else ctx.remove_class)('on')
            return True
        # Escape remains available to menus; the global double tap handles closing.
        if wall and mode=='x11':win.set_default_size(geo.width,geo.height);win.move(geo.x,geo.y)
        elif not wall:win.fullscreen()
        badgecss=Gtk.CssProvider();eventbtn.get_style_context().add_provider(badgecss,900);badge_state=[None]
        def badge():
            val=custom('white-days') or [0,76,8,100,0,0,art[7]];sig=(tuple(val),art[7]);
            if sig==badge_state[0]:return
            badge_state[0]=sig;badgecss.load_from_data(('button,button:hover,button:active,button:checked {background-image:none;background-color:#000;color:'+val[6]+';border:0;box-shadow:none;text-shadow:none;}').encode());eventbtn.set_opacity(val[1]/100);child=eventbtn.get_child()
            if child and isinstance(child,Gtk.Label):
                provider=Gtk.CssProvider();provider.load_from_data(('label {color:'+val[6]+';text-shadow:none;}').encode());child.get_style_context().add_provider(provider,900)
        badge();GLib.timeout_add(500,lambda:(badge(),True)[1]);parts[eventbtn]=('white-days','Header','White Days')
        def editpart(w,key,g,title):
            logo=key=='logo';white=key=='white-days';original=list(([art[0],art[4],8,100,0,0,art[7]] if logo else custom(key) or ([0,76,8,100,0,0,art[7]] if white else fx['bereiche'][g])));dlg=Gtk.Dialog(title=tr('Element appearance · '+title),transient_for=win,modal=True);dlg.add_button(tr('Cancel'),Gtk.ResponseType.CANCEL);dlg.add_button(tr('Apply'),Gtk.ResponseType.OK);area=dlg.get_content_area();pad(area,18,14);mode=Gtk.ComboBoxText();options=('Off','Western digits','Arabic-Indic digits','Mixed digits','Squares','Solid logo') if logo else ('Plain text','Western digit fill','Arabic-Indic digit fill','Mixed digit fill');[mode.append_text(tr(t)) for t in options];mode.set_active(original[0]);col=WheelButton();rgba=Gdk.RGBA();rgba.parse(original[6]);col.set_rgba(rgba);alpha=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,5,100,1);alpha.set_value(original[1]);alpha.set_size_request(220,-1)
            for label,widget in [('Appearance',mode),('Text or artwork color',col),('Opacity (%)',alpha)]:
                if white and widget==mode:continue
                area.pack_start(Gtk.Label(label=tr(label)),False,False,4);area.pack_start(widget,False,False,3)
            keep=None;rownum=next((j for j,(r,n,a,t) in enumerate(entries) if w in (r.translation,n,a,t)),None)
            if rownum is not None:
                keep=Gtk.CheckButton(label=tr('Keep this name Arabic · click to switch'));keep.set_active(fx.get('keep_arabic',{}).get(str(rownum),False));area.pack_start(keep,False,False,2)
            nextcolor=None;nextmode=None
            if g in ('Prayer times','Prayer names'):
                nextcolor=WheelButton();ac=Gdk.RGBA();ac.parse(fx.get('next_color','#ffffff'));nextcolor.set_rgba(ac);nextcolor.get_accessible().set_name(tr('Next prayer color'));area.pack_start(Gtk.Label(label=tr('Next prayer color · name and time')),False,False,3);area.pack_start(nextcolor,False,False,2);nextcolor.connect('color-set',lambda b:(active_preview.update(color='#%02x%02x%02x'%tuple(round(v*255) for v in (b.get_rgba().red,b.get_rgba().green,b.get_rgba().blue))),win.queue_draw()))
                area.pack_start(Gtk.Label(label=tr('When this prayer is next')),False,False,3);nextmode=Gtk.ComboBoxText();nextmode.get_accessible().set_name(tr('When this prayer is next'));[nextmode.append_text(tr(t)) for t in ('Keep normal appearance','Plain text','Western digit fill','Arabic-Indic digit fill','Mixed digit fill')];nextmode.set_active(fx.get('next_fill',{}).get(key,-1)+1);area.pack_start(nextmode,False,False,2)
            cardmode=None;cityurl=None
            if g=='Number cards':
                area.pack_start(Gtk.Label(label=tr('Follow seconds · last digit')),False,False,4);cardmode=Gtk.ComboBoxText();[cardmode.append_text(tr(t)) for t in ('Off','Highlight','Reveal answer','Highlight and reveal')];cardmode.set_active(fx.get('second_card',1));area.pack_start(cardmode,False,False,2)
                boundary=boundary_picker();
            if w==citylabel:
                area.pack_start(Gtk.Label(label=tr('Official Fazilet city link (English timetable)')),False,False,4);cityurl=Gtk.Entry();cityurl.set_width_chars(55);cityurl.set_text(citydata.SOURCE);area.pack_start(cityurl,False,False,2);citymsg=Gtk.Label();area.pack_start(citymsg,False,False,2)
            auto_box=None
            if g in ('Time left','Local time','Prayer times'):
                auto_box=Gtk.CheckButton(label=tr('Original colors by time remaining'));auto_box.set_active(fx.get('left_auto',{}).get(key,False));area.pack_start(auto_box,False,False,3);buttons=box(gap=4);area.pack_start(buttons,False,False,3)
                def choose(btn,value):
                    c=Gdk.RGBA();c.parse(value);col.set_rgba(c);auto_box.set_active(False)
                for label,value in left_swatches(fx['bereiche'][g][6]):
                    b=Gtk.Button(label=tr(label));buttons.pack_start(b,False,False,0);b.connect('clicked',choose,value)
                col.connect('color-set',lambda *_:auto_box.set_active(False))
            sliders={};artmotion=None
            if logo:
                animsel=Gtk.ComboBoxText();animsel.get_accessible().set_name(tr('Animation style'));[animsel.append_text(tr(t)) for t in ['Still', 'Cycle digits', 'Alternate numeral systems', 'Rotate clockwise', 'Cycle, alternate and rotate', 'Wave · bottom left to top right', 'Wave · left to right', 'Wave · right to left', 'Wave · bottom to top']];animsel.set_active(fx['bewegung']);area.pack_start(animsel,False,False,2)
                artmotion=Gtk.CheckButton(label=tr('Animate artwork'));artmotion.set_active(fx.get('animate_art',True));area.pack_start(artmotion,False,False,3)
                movementbox=Gtk.Expander(label=tr('Wave and screen movement'));mb=box(True,3);movementbox.add(mb);area.pack_start(movementbox,False,False,0);bouncebtn=Gtk.CheckButton(label=tr('Bounce around the screen'));bouncebtn.set_active(fx.get('bounce',False));mb.pack_start(bouncebtn,False,False,0);params={}
                ws=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,1,180,1);ws.set_digits(0);ws.set_value(round(60/wave_seconds(fx)));ws.get_accessible().set_name(tr('Wave speed'));area.pack_start(Gtk.Label(label=tr('Wave speed · slide right for faster')),False,False,0);area.pack_start(ws,False,False,0)
                for param,title,lo,hi,base in [('wave_width','Wave width (%)',5,80,30),('wave_contrast','Wave contrast (%)',10,95,66),('bounce_speed','Travel speed (px/s)',10,300,80),('bounce_size','Moving logo size limit (%)',10,90,38)]:
                    linebox=box(gap=8);mb.pack_start(linebox,False,False,0);linebox.pack_start(Gtk.Label(label=tr(title)),False,False,0);spin=Gtk.SpinButton.new_with_range(lo,hi,1);spin.set_value(fx.get(param,base));spin.get_accessible().set_name(tr(title));linebox.pack_end(spin,False,False,0);params[param]=spin
                brightness=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,200,1);brightness.set_value(fx.get('logo_brightness',100));brightness.get_accessible().set_name(tr('Logo brightness (%)'));area.pack_start(Gtk.Label(label=tr('Logo brightness (%)')),False,False,2);area.pack_start(brightness,False,False,0)
                for field,label,upper in [(6,'Number of digits',12000),(3,'Logo size (px)',2200)]:
                    scale=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,100,upper,10);scale.set_digits(0);scale.set_round_digits(0);scale.set_value(art[field]);scale.get_accessible().set_name(tr(label));scale.connect('change-value',lambda s,scroll,v:(s.set_value(10*round(v/10)),True)[1]);area.pack_start(Gtk.Label(label=tr(label)),False,False,3);area.pack_start(scale,False,False,3);sliders[field]=scale
            changed_color=[False];saved_art_color=art[7]
            def preview_color(*_):
                c=col.get_rgba();hexcol='#%02x%02x%02x'%tuple(round(t*255) for t in (c.red,c.green,c.blue));changed_color[0]=True
                if logo:art[7]=hexcol;baseart.queue_draw();frontart.queue_draw()
                else:
                    v=original.copy();v[0]=mode.get_active();v[1]=round(alpha.get_value());v[6]=hexcol;previews[key]=v;badge();win.queue_draw()
            col.connect('color-set',preview_color)
            def apply(_,response):
                if response==Gtk.ResponseType.OK:
                    c=col.get_rgba();original[0]=mode.get_active();original[6]='#%02x%02x%02x'%tuple(round(t*255) for t in (c.red,c.green,c.blue));original[1]=round(alpha.get_value())
                    if cityurl is not None and cityurl.get_text().strip()!=citydata.SOURCE:
                        try:
                            res=subprocess.run([sys.executable,citydata.__file__,'location',cityurl.get_text()],capture_output=True,text=True,timeout=23)
                            if res.returncode:raise ValueError('Could not verify city, timezone and current times. Previous location kept.')
                            citydata.sync_city();put(citylabel,tr('Location'));win.set_title(tr('Prayer Times · ')+tr(citydata.CITY))
                        except (ValueError,OSError,subprocess.TimeoutExpired) as exc:citymsg.set_text(str(exc));return
                    if changed_color[0] and not logo:fx.setdefault('fixed_ink',{})[key]=True
                    if cardmode is not None:fx['second_card']=cardmode.get_active();boundary_setting.set_active_id(boundary.get_active_id())
                    if keep is not None:
                        prior=fx.setdefault('keep_arabic',{}).get(str(rownum),False);fx['keep_arabic'][str(rownum)]=keep.get_active()
                        if prior!=keep.get_active():entries[rownum][0].eng=False
                    if nextcolor is not None and active_preview:fx['next_color']=active_preview['color']
                    if nextmode is not None:fx.setdefault('next_fill',{})[key]=nextmode.get_active()-1
                    if auto_box is not None:fx.setdefault('left_auto',{})[key]=auto_box.get_active()
                    if artmotion is not None:fx['logo_brightness']=round(brightness.get_value());fx['wave_speed']=round(ws.get_value());fx.update({k:v.get_value_as_int() for k,v in params.items()});fx['bounce']=bouncebtn.get_active();motionc.set_active(animsel.get_active());fx['animate_art']=artmotion.get_active();writefx()
                    for field,scale in sliders.items():artwidgets[field].set_value(10*round(scale.get_value()/10))
                    if logo:artwidgets[0].set_active(original[0]);artwidgets[4].set_value(original[1]);artwidgets[7].set_rgba(c);art[7]=original[6];store(artpath,art);baseart.queue_draw();frontart.queue_draw()
                    else:fx.setdefault('elements',{})[key]=original;writefx();badge()
                elif logo and changed_color[0]:art[7]=saved_art_color;baseart.queue_draw();frontart.queue_draw()
                active_preview.clear();previews.pop(key,None);badge();win.queue_draw();dlg.destroy()
            dlg.connect('response',apply);dlg.show_all()
        def power_dialog(*_):
            pop.popdown()
            dlg=Gtk.Dialog(title=tr('Display & power'),transient_for=win,modal=True)
            dlg.add_button(tr('Cancel'),Gtk.ResponseType.CANCEL);dlg.add_button(tr('Apply'),Gtk.ResponseType.OK)
            area=dlg.get_content_area();pad(area,16,12);choices={}
            for key,title in [('quiet','Quiet rendering after board inactivity'),('dim','Dim board after inactivity')]:
                area.pack_start(Gtk.Label(label=tr(title),xalign=0),False,False,4)
                combo=Gtk.ComboBoxText();choices[key]=combo
                for n in controls.IDLE_MINUTES:combo.append(str(n),f'{n} min' if n else tr('Never'))
                if not combo.set_active_id(str(power.get(key,0))):combo.set_active(0)
                area.pack_start(combo,False,False,2)
            desktop=os.getenv('XDG_CURRENT_DESKTOP','').lower().split(':')
            cmd=(['gnome-control-center','power'] if 'gnome' in desktop else ['xfce4-power-manager-settings'] if 'xfce' in desktop else [])
            system=Gtk.Button(label=tr('Display off / Never: desktop power settings'))
            system.set_sensitive(bool(cmd and shutil.which(cmd[0])))
            def open_system(*_):
                try:subprocess.Popen(cmd)
                except OSError:system.set_sensitive(False)
            system.connect('clicked',open_system);area.pack_start(system,False,False,5)
            def finish(_,response):
                if response==Gtk.ResponseType.OK:
                    power.update({k:int(c.get_active_id()) for k,c in choices.items()});store(power_path,power)
                activity();dlg.destroy()
            dlg.connect('response',finish);dlg.show_all()
        def readout_dialog(*_):
            pop.popdown()
            dlg=Gtk.Dialog(title=tr('Readout format'),transient_for=win,modal=True)
            dlg.add_buttons(tr('Cancel'),Gtk.ResponseType.CANCEL,tr('Apply'),Gtk.ResponseType.OK)
            grid=Gtk.Grid(column_spacing=15,row_spacing=6,margin=15);dlg.get_content_area().add(grid)
            readers={}
            for i,(key,title) in enumerate((('clock','Clock'),('left','Countdown')),1):
                grid.attach(Gtk.Label(label=tr(title)),i,0,1,1);readers[key]={}
                for row,(field,name) in enumerate((('seconds','Show seconds'),('hm','HH:MM separator'),('ms','MM:SS separator'),('scale','Seconds size (%)'),('gap','Separator spacing (%)'),('fill','Readout lettering'),('heading','Heading script')),1):
                    if i==1:grid.attach(Gtk.Label(label=tr(name),xalign=0),0,row,1,1)
                    val=readprefs[key][field]
                    if field in ('seconds','hm','ms'):
                        widget=Gtk.CheckButton();widget.set_active(val);read=widget.get_active
                    elif field in ('fill','heading'):
                        widget=Gtk.ComboBoxText()
                        choices=[('inherit','Use style'),('plain','Plain text'),('micro','Mixed digit fill')] if field=='fill' else [('both','Interface + Arabic'),('interface','Interface language'),('arabic','Arabic'),('latin','Transliteration'),('learn','Arabic + transliteration'),('none','No heading')]
                        for opt,label in choices:widget.append(opt,tr(label))
                        widget.set_active_id(val);read=widget.get_active_id
                    else:
                        widget=Gtk.SpinButton.new_with_range(25 if field=='scale' else 0,125 if field=='scale' else 15,1);widget.set_value(val);read=widget.get_value_as_int
                    widget.get_accessible().set_name(tr(title)+': '+tr(name));grid.attach(widget,i,row,1,1);readers[key][field]=read
            def finish(_,response):
                if response==Gtk.ResponseType.OK:
                    draft=readout.preferences({key:{field:get() for field,get in fields.items()} for key,fields in readers.items()});store(readout_path,draft);readprefs.update(draft);activity();update();win.queue_draw()
                dlg.destroy()
            dlg.connect('response',finish);dlg.show_all()
        def shade(w,cr):
            if render_idle[1]:cr.set_source_rgba(0,0,0,.65);cr.paint()
            return False
        win.connect_after('draw',shade)
        def background_editor():
            dlg=Gtk.Dialog(title=tr('Edit background'),transient_for=win,modal=True);dlg.add_button(tr('Done'),Gtk.ResponseType.CLOSE);area=dlg.get_content_area();pad(area,14,10);row=box(gap=10);area.pack_start(row,False,False,3);row.pack_start(Gtk.Label(label=tr('Background color')),False,False,0);c=Gdk.RGBA();c.parse(palette['Background']);sw=WheelButton(rgba=c);row.pack_end(sw,False,False,0)
            def recolor(b):
                c=b.get_rgba();palette['Background']='#%02x%02x%02x'%tuple(round(v*255) for v in (c.red,c.green,c.blue));store(palpath,palette);palcss();win.queue_draw()
            sw.connect('color-set',recolor);rr.reparent(area)
            powerbtn=Gtk.Button(label=tr('Display & power'));area.pack_start(powerbtn,False,False,3);area.reorder_child(powerbtn,0);powerbtn.connect('clicked',lambda *_:(dlg.response(Gtk.ResponseType.CLOSE),power_dialog()))
            def finish(*_):rr.reparent(rp);dlg.destroy()
            dlg.connect('response',finish);dlg.show_all()
        def editclick(gesture,n,x,y):
            hits=[]
            for w,(key,g,title) in parts.items():
                if not w.get_mapped():continue
                p=w.translate_coordinates(win,0,0);a=w.get_allocation()
                if p and p[0]<=x<p[0]+a.width and p[1]<=y<p[1]+a.height:hits.append((a.width*a.height,w,key,g,w.get_text() if isinstance(w,Gtk.Label) and w.get_text() else title))
            if hits:_,w,key,g,title=min(hits,key=lambda t:t[0])
            elif region[0].contains_point(int(x),int(y)):w,key,g,title=win,'logo','','Arch logo'
            else:background_editor();return True
            editpart(w,key,g,title);return True
        if not wall:
            def route_event(ev,*_):
                if ev.type==Gdk.EventType.BUTTON_PRESS and ev.button.button==3 and ev.get_window() and ev.get_window().get_toplevel()==win.get_window():
                    activity();_,wx,wy=win.get_window().get_origin();xx,yy=ev.get_root_coords()[-2:];
                    if editclick(None,1,xx-wx,yy-wy):return
                Gtk.main_do_event(ev)
            Gdk.Event.handler_set(route_event,None)
        # One entry point per editor; keep layout and device settings separate.
        for duplicate in [rb,motionc.get_parent(),*[artwidgets[i].get_parent() for i in (0,3,4,6,7)]]:duplicate.set_no_show_all(True);duplicate.hide()
        saver=Gtk.CheckButton(label=tr('CPU saver · logo and rain'));saver.set_active(fx.get('cpu_saver',False));saver.connect('toggled',lambda btn:(readfx(),fx.update(cpu_saver=btn.get_active()),writefx()));panel.pack_start(saver,False,False,0)
        shortcut=Gtk.Button(label=tr('Edit Arch logo'));shortcut.connect('clicked',lambda *_:(pop.popdown(),editpart(win,'logo','','Arch logo')));panel.pack_start(shortcut,False,False,0)
        powerbtn=Gtk.Button(label=tr('Display & power'));powerbtn.connect('clicked',power_dialog);panel.pack_start(powerbtn,False,False,0)
        readbtn=Gtk.Button(label=tr('Readout format'));readbtn.connect('clicked',readout_dialog);panel.pack_start(readbtn,False,False,0)
        ui.add_setting(Gtk, panel)
        groups_ui={};existing=list(panel.get_children())
        for heading in ('Board and language','Artwork and styles','Learning cards','Display and schedule'):
            ex=Gtk.Expander(label=tr(heading));group=box(True,5);ex.add(group);panel.pack_start(ex,False,False,0);groups_ui[heading]=group
        for item in existing:
            if item is rb:continue
            label=item.get_text() if isinstance(item,Gtk.Label) else '';group='Board and language'
            if item in (saver,shortcut,more,fxbtn,launchmenu,paints):group='Artwork and styles'
            if item in (scombo,below,texture,boundary_label,boundary_setting) or label in (tr('Seconds learning card'),tr('Seconds card lettering')):group='Learning cards'
            if item in (edit,powerbtn) or label.startswith('Monitor schedule'):group='Display and schedule'
            item.reparent(groups_ui[group])
        panel.pack_start(reset,False,False,0)
        hint=Gtk.Label(label=tr('Right-click the background for rain, or an item for its appearance.'));hint.set_line_wrap(True);panel.pack_end(hint,False,False,2);panel.show_all()
        win.show_all()
        if wall:
            gear.hide();close.hide()
            if mode=='x11':win.get_window().lower()
            win.get_window().set_pass_through(not suite_wall)
        apply();update();timer=GLib.timeout_add_seconds(1,update)
        def cleanup(*_):frametimer[0] and GLib.source_remove(frametimer[0]);GLib.source_remove(timer);Gtk.StyleContext.remove_provider_for_screen(screen,css);Gtk.StyleContext.remove_provider_for_screen(screen,pcss)
        win.connect('destroy',cleanup)
        if not wall:win.present()
    app=Gtk.Application(application_id=('io.github.archprayerboard.Hintergrund' if wall else 'io.github.archprayerboard.Gebetszeiten'));app.connect('activate',activate);return app


def main():
    from gi.repository import GLib
    ui.watch_preference(GLib)
    def source():
        import data
        return data.snapshot()

    if '--bar' in sys.argv:
        from prayer_bar import run
        return run(source)
    return make_application(source,'--wall' in sys.argv).run(sys.argv[:1])


if __name__ == '__main__':
    sys.exit(main())
