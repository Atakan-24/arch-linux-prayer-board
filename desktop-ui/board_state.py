"""The board owns its times. The shell does not infer a religious deadline."""
from datetime import datetime, timezone
from pathlib import Path
import json,os,subprocess,sys
from practice import read,write

def upcoming(days,now):
 rows=[]
 for day,entries in days.items():
  for k,v in entries.items():
   try:
    t=datetime.fromisoformat(v)
    if t.tzinfo and t.date().isoformat() in (day,) and t>now:rows.append((t,k))
   except (TypeError,ValueError):continue
 if not rows:return None
 t,k=min(rows);return k,t

def due(confirmed_end,now,minutes):
 return bool(confirmed_end and confirmed_end.tzinfo and 0<=minutes*60-(confirmed_end-now).total_seconds()<30 and confirmed_end>now)

def gui():
 import gi;gi.require_version('Gtk','3.0');from gi.repository import Gtk,GLib
 class Board(Gtk.Application):
  def do_activate(self):
   if self.get_active_window():self.get_active_window().present();return
   w=Gtk.ApplicationWindow(application=self,title='Desert Matrix · Prayer & media');w.set_position(Gtk.WindowPosition.CENTER);b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8,margin=16);w.add(b);self.next=Gtk.Label();b.add(self.next);self.info=Gtk.Label();b.add(self.info);self.prayer=Gtk.ComboBoxText();[self.prayer.append_text(x) for x in ('Fajr','Zuhr','Asr','Maghrib','Ishâ')];self.prayer.set_active(0);b.add(self.prayer);self.data=Path.home()/'.config/Hermes/plugin-files/data/desert-matrix/times.json';self.state=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'desert-matrix/prayer-status.json';self.message=Gtk.Label();b.add(self.message)
   def mark(flag):
    from zoneinfo import ZoneInfo
    k=self.prayer.get_active_text();data=read(self.data);source=data.get('source','');date=datetime.now(ZoneInfo('Africa/Cairo')).date().isoformat()
    if not source.endswith('/egypt/cairo/') or k not in data.get('days',{}).get(date,{}):self.message.set_text('No confirmed Cairo entry for today');return
    key=f'{source}|{date}|{k}';v=read(self.state)
    if flag:v[key]=True
    else:v.pop(key,None)
    write(self.state,v);self.message.set_text(k+(' · Marked' if flag else ' · Not marked'))
   def media(op):
    import shutil
    if not shutil.which('playerctl'):self.message.set_text('No media controller');return
    p=subprocess.run(['playerctl',op],capture_output=True,text=True);self.message.set_text('Media: '+op if p.returncode==0 else 'No active media player')
   for label,fn in [('I prayed',lambda:mark(True)),('Undo mark',lambda:mark(False)),('Quran practice',lambda:subprocess.Popen([sys.executable,str(Path(__file__).with_name('practice.py'))])),('Music · play / pause',lambda:media('play-pause')),('Music · stop',lambda:media('stop'))]:
    a=Gtk.Button(label=label);a.connect('clicked',lambda _,f=fn:f());b.add(a)
   def tick():
    now=datetime.now(timezone.utc)
    try:r=upcoming(read(self.data).get('days',{}),now)
    except (OSError,ValueError):r=None
    if r:
     name,t=r;minutes,seconds=divmod(int((t-now).total_seconds()),60);self.next.set_text(f'{name}   {minutes//60:02}:{minutes%60:02}:{seconds:02}')
    else:self.next.set_text('Board times unavailable')
    self.info.set_text('Prayer-end deadline: not supplied');return True
   tick();GLib.timeout_add_seconds(1,tick);w.show_all()
 return Board(application_id='local.desertmatrix.BoardControls').run(sys.argv)
if __name__=='__main__':sys.exit(gui())
