from pathlib import Path
import gi,json,subprocess,sys
import data
gi.require_version('Gtk','3.0');from gi.repository import Gtk,Gio
app=Gtk.Application(application_id='io.github.archprayerboard.Location')
def show(app):
 if app.get_active_window():app.get_active_window().present();return
 countries=json.loads(Path(__file__).with_name('city-list.json').read_text());land,city=data.SOURCE.rstrip('/').split('/')[-2:];pretty=lambda s:s.replace('-',' ').title();win=Gtk.ApplicationWindow(application=app,title='Prayer Time');box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8);box.set_border_width(18);win.add(box);info=Gtk.Label(label='Selected: '+pretty(land)+' · '+data.CITY);box.pack_start(info,False,False,0);fields=[]
 for title in ('Country','City'):
  box.pack_start(Gtk.Label(label=title,xalign=0),False,False,0);c=Gtk.ComboBoxText();c.get_accessible().set_name(title);box.pack_start(c,False,False,0);fields.append(c)
 a,b=fields
 for k in countries:a.append(k,pretty(k))
 def cities(*_):
  k=a.get_active_id();b.remove_all()
  for s in countries[k]:b.append(s,pretty(s))
  if k==land:b.set_active_id(city)
  else:b.set_active(0)
 a.connect('changed',cities);a.set_active_id(land);button=Gtk.Button(label='Apply');box.pack_start(button,False,False,0)
 def save(*_):
  url='https://fazilettakvimi.com/en/namaz-vakitleri/'+a.get_active_id()+'/'+b.get_active_id()+'/'
  if url!=data.SOURCE:
   r=subprocess.run([sys.executable,data.__file__,'location',url],capture_output=True)
   if r.returncode:info.set_text('Could not verify this timetable. Previous city kept.');return
  win.close()
 button.connect('clicked',save);board=Gtk.Button(label='Open prayer board');board.connect('clicked',lambda *_:(subprocess.Popen([sys.executable,str(Path(__file__).with_name('view.py'))]),win.close()));box.pack_start(board,False,False,0);win.show_all()
app.connect('activate',show);app.run(None)
