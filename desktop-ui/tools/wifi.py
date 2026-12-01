#!/usr/bin/python3
import gi,subprocess as sp,threading
from pathlib import Path
gi.require_version('Gtk','3.0');gi.require_version('NM','1.0');from gi.repository import Gtk,Gdk,GLib,NM
client=NM.Client.new(None);w=Gtk.Window(title='WLAN');w.set_default_size(445,450);w.set_border_width(16);v=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=9);w.add(v);css=Gtk.CssProvider();css.load_from_data(b'window,box,list,scrolledwindow,row,entry {background:#000;color:#f3dfbd} button {background:#201910;color:#f1cf98;border:1px solid #826a49} row:selected {background:#4a3925;color:#fff1d2}');Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,800);msg=Gtk.Label(label='Netz auswählen, dann verbinden.',xalign=0);v.add(msg);sc=Gtk.ScrolledWindow();v.pack_start(sc,True,True,0);ls=Gtk.ListBox();sc.add(ls);bar=Gtk.Box(spacing=6);v.add(bar)
def fill(*_):
 for r in ls.get_children():ls.remove(r)
 seen=set();aps=[]
 for dev in client.get_devices():
  if not isinstance(dev,NM.DeviceWifi):continue
  cur=dev.get_active_access_point()
  for ap in dev.get_access_points():
   ss=ap.get_ssid();name=NM.utils_ssid_to_utf8(ss.get_data()) if ss else '';aps.append((ap==cur,-ap.get_strength(),name,ap,dev))
 for active,neg,name,ap,dev in sorted(aps,key=lambda a:(not a[0],a[1])):
  if not name or name in seen:continue
  seen.add(name);r=Gtk.ListBoxRow();r.ap=ap;r.dev=dev;r.name_=name;l=Gtk.Label(label=('✓  ' if active else '')+name+'    ·    '+str(-neg)+' %',xalign=0,margin=8);r.add(l);ls.add(r)
 ls.show_all()
def connect(*_):
 r=ls.get_selected_row()
 if not r:return
 ap=r.ap;dev=r.dev
 if dev.get_active_access_point()==ap:msg.set_text('Du bist mit diesem Netz verbunden.');return
 saved=next((c for c in client.get_connections() if ap.connection_valid(c) and dev.connection_valid(c)),None);pw=''
 if not saved and (ap.get_flags() or ap.get_rsn_flags() or ap.get_wpa_flags()):
  d=Gtk.Dialog(title='WLAN-Passwort',transient_for=w,modal=True);d.add_buttons('Abbrechen',Gtk.ResponseType.CANCEL,'Verbinden',Gtk.ResponseType.OK);e=Gtk.Entry(visibility=False,placeholder_text='Passwort eingeben oder einfügen');show=Gtk.CheckButton(label='Passwort anzeigen');show.connect('toggled',lambda b:e.set_visibility(b.get_active()));d.get_content_area().add(e);d.get_content_area().add(show);d.set_default_response(Gtk.ResponseType.OK);e.set_activates_default(True);d.show_all();ok=d.run();pw=e.get_text();d.destroy();
  if ok!=Gtk.ResponseType.OK or not pw:return
 args=['nmcli','--wait','25'];args+=['connection','up','uuid',saved.get_uuid(),'ifname',dev.get_iface()] if saved else ['--ask','device','wifi','connect',ap.get_bssid(),'ifname',dev.get_iface()];msg.set_text('Verbindung wird hergestellt …');btn.set_sensitive(False)
 def work():
  try:ok=sp.run(args,input=pw+'\n',text=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=35).returncode==0
  except (OSError,sp.TimeoutExpired):ok=False
  def finish():btn.set_sensitive(True);msg.set_text('Verbunden.' if ok else 'Nicht verbunden. Passwort prüfen oder „Weitere Optionen“ öffnen.');fill();return False
  GLib.idle_add(finish)
 threading.Thread(target=work,daemon=True).start()
def scan(*_):
 for dev in client.get_devices():
  if isinstance(dev,NM.DeviceWifi):dev.request_scan_async(None,None,None)
 GLib.timeout_add_seconds(3,lambda:(fill(),False)[1]);fill()
for text,fn in [('Verbinden',connect),('Neu suchen',scan),('Weitere Optionen',lambda *_:sp.Popen(['nm-connection-editor']))]:
 b=Gtk.Button(label=text);bar.add(b);b.connect('clicked',fn)
 if text=='Verbinden':btn=b
ls.connect('row-activated',connect);w.connect('destroy',Gtk.main_quit);fill();w.show_all();Gtk.main()
