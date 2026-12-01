"""Standalone public desktop controls. System policy remains with the distribution."""
import os, sys, subprocess as sp, shutil
from pathlib import Path
import gi
gi.require_version('Gtk','3.0');from gi.repository import Gtk,Gdk
D=Path(__file__).resolve().parent
commands={'App-Rad':['python3',D/'foreground.py','wheel'],'Gebetstafel':['python3',D.parent/'app/view.py'],'Leisten starten':['python3',D/'panel_action.py','start'],'Arbeitsflächen':['python3',D/'foreground.py'],'Terminal':['python3',D/'tools/native.py'],'WLAN':['python3',D/'tools/wifi.py'],'Bluetooth':['blueman-manager'],'Ton':['python3',D/'tools/audio.py'],'Bereichsfoto':['python3',D/'tools/area.py'],'Dateien':['thunar'],'Standort':['python3',D.parent/'app/city-picker.py'],'Zeiten laden':['python3',D.parent/'app/data.py','refresh'],'Terminal einstellen':['python3',D/'tools/normal.py','--settings'],'Quran':['python3',D/'board_state.py'],'Üben':['python3',D/'practice.py']}
power={'Sperren':['i3lock','-i',D/'art/login.png'],'Bereitschaft':['systemctl','suspend'],'Abmelden':['bspc','quit'],'Neu starten':['systemctl','reboot'],'Ausschalten':['systemctl','poweroff']}
css=Gtk.CssProvider();css.load_from_data(b'window,grid,box {background:#050402;} label {color:#e6c797;} button {background:#100d09;color:#efd7ad;border:1px solid #796044;padding:10px;} button:hover {background:#382916;}');Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,750)
w=Gtk.Window(title='Desert Matrix');w.set_position(Gtk.WindowPosition.CENTER);w.set_border_width(18);v=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);w.add(v);v.add(Gtk.Label(label='DESERT MATRIX   /   Desktop'));g=Gtk.Grid(column_spacing=6,row_spacing=6);v.add(g)
def dialog(text,confirm=False):
 d=Gtk.MessageDialog(transient_for=w,modal=True,message_type=Gtk.MessageType.QUESTION if confirm else Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK_CANCEL if confirm else Gtk.ButtonsType.OK,text=text);r=d.run();d.destroy();return r==Gtk.ResponseType.OK
def run(_,name):
 args=(commands|power)[name];
 if not shutil.which(args[0]):return dialog('Nicht installiert: '+args[0])
 if name in power:
  if not dialog(name+' wirklich ausführen?',True):return
  r=sp.run(args,capture_output=True,text=True);return dialog(r.stderr.strip() or 'Aktion nicht verfügbar') if r.returncode else None
 sp.Popen(args)
for i,n in enumerate([*commands,*power]):
 b=Gtk.Button(label=n)
 if n in power:
  from gi.repository import GdkPixbuf
  icon=D/'art'/({'Neu starten':'Neustart'}.get(n,n)+'.png');b.set_image(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icon),34,34,True)));b.set_always_show_image(True)
 g.attach(b,i%4,i//4,1,1);b.connect('clicked',run,n)
w.connect('destroy',Gtk.main_quit);w.show_all();Gtk.main()
