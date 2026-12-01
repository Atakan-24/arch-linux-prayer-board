"""Conservative notification evaluation; never infer a deadline from the next entry."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
import subprocess,shutil,os
from practice import read,write
PRAYERS=('Fajr','Zuhr','Asr','Maghrib','Ishâ')
def events(data,ends,config,marked,last,now):
 if last is None or not timedelta(0)<now-last<=timedelta(seconds=30):return []
 found=[];source=data.get('source','')
 for day,entries in data.get('days',{}).items():
  for name,iso in entries.items():
   if name not in PRAYERS or name not in config.get('enabled',[]):continue
   start=datetime.fromisoformat(iso);base=f'{source}|{day}|{name}'
   if not start.tzinfo:continue
   if last<start<=now:found.append((base+'|start',day,name,'start'))
   end=ends.get(day,{}).get(name)
   if not end or marked.get(base):continue
   end=datetime.fromisoformat(end)
   if not end.tzinfo or end<=start:continue
   for n in set(config.get('thresholds',[])).intersection({10,20,40}):
    alarm=end-timedelta(minutes=n)
    if start<=alarm and last<alarm<=now<end:found.append((base+'|'+str(n),day,name,'reminder '+str(n)+' min'))
 return found
class Controller:
 def __init__(self):
  self.cfg=Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))/'desert-matrix-v6';self.state=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'desert-matrix';self.last=None;self.player=None
 def stop(self):
  if self.player and self.player.poll() is None:self.player.terminate()
  self.player=None
 def tick(self):
  import json
  from datetime import timezone
  cfg=read(self.cfg/'alerts.json');now=datetime.now(timezone.utc);last,self.last=self.last,now
  if not cfg.get('enabled') or last is None:return True
  data=read(Path.home()/'.config/Hermes/plugin-files/data/desert-matrix/times.json');confirmed=read(self.cfg/'confirmed-ends.json');ends=confirmed.get('days',{}) if confirmed.get('source')==data.get('source') else {};seen=read(self.state/'delivered.json');hits=events(data,ends,cfg,read(self.state/'prayer-status.json'),last,now)
  for key,day,name,kind in hits:
   if key in seen:continue
   seen[key]=day;write(self.state/'delivered.json',seen)
   if shutil.which('notify-send'):subprocess.Popen(['notify-send','--app-name=Desert Matrix',name,kind])
   audio=cfg.get('audio','');p=Path(audio) if audio else None
   if kind!='start' or not p or not p.is_absolute() or not p.is_file():continue
   # Never wake the display or compete with another active audio stream.
   if not shutil.which('xset') or 'Monitor is On' not in subprocess.run(['xset','q'],capture_output=True,text=True,timeout=2).stdout:continue
   if not shutil.which('pactl'):continue
   sinks=subprocess.run(['pactl','list','short','sink-inputs'],capture_output=True,text=True,timeout=2)
   if sinks.returncode or sinks.stdout.strip():continue
   self.stop();self.player=subprocess.Popen(['mpv','--no-config','--no-video','--no-terminal','--volume='+str(max(0,min(100,int(cfg.get('volume',35))))),'--',str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  return True
 def settings(self):
  from gi.repository import Gtk
  cfg=read(self.cfg/'alerts.json');d=Gtk.Dialog(title='Prayer notifications and Adhan');d.add_button('Cancel',Gtk.ResponseType.CANCEL);d.add_button('Apply',Gtk.ResponseType.OK);b=d.get_content_area();b.set_spacing(5);b.set_border_width(14);box={}
  for k in PRAYERS:
   t=Gtk.CheckButton(label=k);t.set_active(k in cfg.get('enabled',[]));b.add(t);box[k]=t
  b.add(Gtk.Label(label='Reminders only with separately confirmed end times.'));times={}
  for n in (40,20,10):
   t=Gtk.CheckButton(label=f'{n} minutes');t.set_active(n in cfg.get('thresholds',[40,20]));b.add(t);times[n]=t
  audio=Gtk.FileChooserButton(title='Optional local Adhan file',action=Gtk.FileChooserAction.OPEN);b.add(audio)
  if cfg.get('audio'):audio.set_filename(cfg['audio'])
  silent=Gtk.CheckButton(label='Notification only');silent.set_active(not cfg.get('audio'));b.add(silent);vol=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1);vol.set_value(cfg.get('volume',35));b.add(vol);stop=Gtk.Button(label='Stop Adhan');stop.connect('clicked',lambda *_:self.stop());b.add(stop);d.show_all();ans=d.run()
  if ans==Gtk.ResponseType.OK:write(self.cfg/'alerts.json',dict(enabled=[k for k,t in box.items() if t.get_active()],thresholds=[n for n,t in times.items() if t.get_active()],audio='' if silent.get_active() else (audio.get_filename() or ''),volume=int(vol.get_value())))
  d.destroy()
