"""Desert Matrix V6: an optional foreground for the existing board on bspwm."""
import math, os, sys, subprocess, signal, shutil
from pathlib import Path
from launchpad import Gtk,Gdk,Gio,GLib,catalog
import gi
gi.require_version('Wnck','3.0')
from gi.repository import Wnck
ROLES=[('Hermes','user-available-symbolic',['com.nousresearch.hermes.desktop']),('Claude Code','utilities-terminal',['dm-claude-code.desktop']),('Terminal','utilities-terminal-symbolic',['desert-suite-terminal.desktop','kitty.desktop','xfce4-terminal.desktop','xterm.desktop']),('Browser','web-browser-symbolic',['firefox.desktop','chromium.desktop']),('Files','folder-symbolic',['thunar.desktop','org.gnome.Nautilus.desktop']),('Quran & Prayer','accessories-dictionary-symbolic',['desert-matrix-prayer.desktop','gebetszeiten-kairo.desktop','arch-prayer-board.desktop'])]
CSS=b'window, menu, popover, entry {background:#15120f;color:#eddec2} button {background:#211c16;color:#eddec2;border:1px solid #66523b;border-radius:8px;padding:4px} button:focus,button:hover,button:checked {border-color:#f1c888;background:#493722} button:disabled {color:#aaa096} label {color:#eddec2} menuitem:hover,menuitem:selected {background:#493722} .role {background:#191611;border:1px solid #af8e60;border-radius:7px;font-size:16px} .role:focus,.role:hover,.role:focus label {background:#efd19e;color:#201a12} .role:focus {outline:2px solid #efd19e;outline-offset:2px} .task {padding:6px 12px} menuitem {padding:7px 12px}'
def cmd(*xs):return subprocess.run(xs,timeout=4,capture_output=True,text=True)
def pop(parent,items):
 m=Gtk.Menu();parent._menu=m
 for text,fn in items:
  a=Gtk.MenuItem(label=text);a.connect('activate',lambda _,f=fn:f());m.append(a)
 m.show_all();m.popup_at_widget(parent,Gdk.Gravity.NORTH_WEST,Gdk.Gravity.SOUTH_WEST,None)
def action(label,cb):
 b=Gtk.Button(label=label);b.connect('clicked',lambda *_:cb());return b
def shellwindow(name,kind):
 w=Gtk.Window(title=name);w.set_decorated(False);w.set_type_hint(kind);w.set_skip_taskbar_hint(True);w.set_skip_pager_hint(True);w.set_keep_above(True);w.set_resizable(False);return w
def launch(app,window):
 try:
  if app.launch([],Gdk.Display.get_default().get_app_launch_context()):window.destroy()
 except GLib.Error as e:
  dlg=Gtk.MessageDialog(transient_for=window,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text=e.message);dlg.run();dlg.destroy()
def wheel():
 import socket,fcntl,json
 rt=Path(os.environ['XDG_RUNTIME_DIR']);sockpath=str(rt/'dm-wheel.sock');lock=(rt/'dm-wheel.lock').open('a');sock=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM)
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:
  sock.sendto(b'close',sockpath);sys.exit(0)
 Path(sockpath).unlink(missing_ok=True);sock.bind(sockpath);sock.setblocking(False)
 pref=Path.home()/'.config/desert-matrix-v6/dock-style.json';from practice import read,write
 cfg=read(pref);apps=catalog();w=shellwindow('Arch wheel',Gdk.WindowTypeHint.DIALOG);w.set_position(Gtk.WindowPosition.NONE);w.connect('destroy',lambda *_:Gtk.main_quit());w.connect('key-press-event',lambda _,e:(w.destroy() or True) if e.keyval==Gdk.KEY_Escape else False)
 w._single=(lock,sock);GLib.io_add_watch(sock.fileno(),GLib.IO_IN,lambda *_:(w.destroy(),False)[1]);w.connect('destroy',lambda *_:Path(sockpath).unlink(missing_ok=True))
 stack=Gtk.Stack();w.add(stack);canvas=Gtk.Fixed();stack.add_named(canvas,'ring');size=min(600,Gdk.Screen.get_default().get_height()-64,Gdk.Screen.get_default().get_width()-32);canvas.set_size_request(size,size);mid=size/2;r=size*.34
 disk=Gtk.DrawingArea();disk.set_size_request(size,size);canvas.put(disk,0,0)
 def draw(_,c):
  for radius in (r,):c.set_source_rgb(.67,.53,.34);c.set_line_width(1.8);c.arc(mid,mid-12,radius,0,2*math.pi);c.stroke()
 disk.connect('draw',draw);first=None;buttons=[]
 for i,(label,icon,keys) in enumerate(ROLES):
  found=apps.get(cfg.get('slots',{}).get(str(i))) or next((apps[k] for k in keys if k in apps),None);label=found.get_display_name() if found and str(i) in cfg.get('slots',{}) else label;b=Gtk.Button();b._choice=found;b._title=label;b._fallback=icon;b.get_style_context().add_class('role');buttons.append(b);b.set_size_request(150,76);b.get_accessible().set_name(label);b.set_tooltip_text(found.get_display_name() if found else label+' · Not installed');b.connect('clicked',lambda btn:launch(btn._choice,w) if btn._choice else None);a=-math.pi/2+i*math.pi/3;canvas.put(b,int(mid+r*math.cos(a)-75),int(mid-12+r*math.sin(a)-38));first=first or (b if found else None)
 def paint():
  for b in buttons:
   b.set_label(b._title);b.set_image_position(Gtk.PositionType.TOP);img=Gtk.Image.new_from_gicon(b._choice.get_icon(),Gtk.IconSize.DIALOG) if b._choice and b._choice.get_icon() else Gtk.Image.new_from_icon_name(b._fallback,Gtk.IconSize.DIALOG);img.set_pixel_size(31);b.set_image(None if cfg.get('text') else img);b.set_always_show_image(True);b.set_tooltip_text(b._choice.get_display_name() if b._choice else b._title);b.get_accessible().set_name(b._title)
 def switch(*_):cfg['text']=not cfg.get('text');write(pref,cfg);paint()
 def edit(b,e,i):
  if e.button!=3:return False
  menu=Gtk.Menu();b._edit=menu;mode=Gtk.MenuItem(label='Icons anzeigen' if cfg.get('text') else 'Schrift anzeigen');mode.connect('activate',switch);menu.append(mode);item=Gtk.MenuItem(label='App an diesem Platz ändern');menu.append(item);item.connect('activate',lambda *_:browse(i))
  menu.show_all();menu.popup_at_pointer(e);return True
 for i,b in enumerate(buttons):b.connect('button-press-event',edit,i)
 paint()
 def close_key():
  from gi.repository import GdkX11
  pair=Gtk.Box(spacing=3);w.set_skip_taskbar_hint(False)
  for label,title,fn in [('−','Minimieren',lambda:cmd('bspc','node',hex(w.get_window().get_xid()),'-g','hidden=on')),('×','Schließen',w.close)]:
   btn=action(label,fn);btn.set_size_request(55,44);btn.get_child().set_markup('<span size="xx-large">'+label+'</span>');btn.set_tooltip_text(title);btn.get_accessible().set_name(title);pair.add(btn)
  return pair
 editing=[None]
 body=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10,margin=12);stack.add_named(body,'search');head=Gtk.Box(spacing=8);body.add(head);heading=Gtk.Label(label='Alle Apps',xalign=0);head.pack_start(heading,True,True,0);head.pack_end(close_key(),False,False,0);entry=Gtk.SearchEntry(placeholder_text='Apps suchen …');body.pack_start(entry,False,False,0);scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);rows=Gtk.Grid(column_spacing=6,row_spacing=6);rows.set_column_homogeneous(True);scroll.add(rows);body.pack_start(scroll,True,True,0);matches=[]
 def browse(i=None):
  entry.show();editing[0]=i;heading.set_text('Alle Apps' if i is None else 'App wählen für Platz '+str(i+1));entry.set_text('');filter_apps();stack.set_visible_child_name('search');entry.grab_focus()
 def choose_app(app):
  i=editing[0]
  if i is None:return launch(app,w)
  cfg.setdefault('slots',{})[str(i)]=app.get_id();write(pref,cfg);buttons[i]._choice=app;buttons[i]._title=app.get_display_name();paint();editing[0]=None;stack.set_visible_child_name('ring');buttons[i].grab_focus()
 def pick_slot(*_):
  for child in rows.get_children():child.destroy()
  matches.clear();heading.set_text('Welchen Platz ändern?');entry.hide()
  for i,b in enumerate(buttons):rows.attach(action(str(i+1)+' · '+b._title,lambda i=i:(entry.show(),browse(i),filter_apps())),i%2,i//2,1,1)
  rows.show_all()
 head.pack_start(action('Rad anpassen',pick_slot),False,False,0)
 def filter_apps(*_):
  from gi.repository import Pango
  for child in rows.get_children():child.destroy()
  matches.clear();query=entry.get_text().strip().casefold()
  for app in apps.values():
   title=app.get_display_name()
   if query not in title.casefold():continue
   btn=Gtk.Button();btn.get_style_context().add_class('app-tile');btn.set_tooltip_text(title);btn.get_accessible().set_name(title);col=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5,margin=4);btn.add(col);icon=app.get_icon();im=Gtk.Image.new_from_gicon(icon,Gtk.IconSize.DIALOG) if icon else Gtk.Image.new_from_icon_name('application-x-executable',Gtk.IconSize.DIALOG);im.set_pixel_size(44);col.add(im);lab=Gtk.Label(label=title);lab.set_ellipsize(Pango.EllipsizeMode.END);lab.set_max_width_chars(12);col.add(lab);idx=len(matches);matches.append(btn);rows.attach(btn,idx%4,idx//4,1,1);btn.connect('clicked',lambda _,a=app:choose_app(a))
  if not matches:rows.attach(Gtk.Label(label='Keine App gefunden',margin=16),0,0,4,1)
  rows.show_all();scroll.get_vadjustment().set_value(0)
 entry.connect('stop-search',lambda *_:w.close())
 def shortcut(_,e):
  if stack.get_visible_child_name()!='ring':return False
  key=Gdk.keyval_name(e.keyval) or '';key=key.removeprefix('KP_')
  if key not in ('1','2','3','4','5','6'):return False
  b=buttons[int(key)-1]
  if b.get_sensitive():b.clicked()
  return True
 w.connect('key-press-event',shortcut);canvas.set_focus_chain(buttons);
 entry.connect('search-changed',filter_apps);entry.connect('activate',lambda *_:matches and matches[0].clicked());body.pack_end(action('← Arch wheel',lambda:stack.set_visible_child_name('ring')),False,False,0);filter_apps();more=Gtk.Button();more.set_name('rad-mitte');more.set_size_request(80,80);more.get_accessible().set_name('Alle Apps');more.set_tooltip_text('Alle Apps öffnen · Rechtsklick auf eine App zum Ändern');more.connect('clicked',lambda *_:browse());logo=Gtk.DrawingArea();logo.set_size_request(56,56)
 try:arch_gold=json.loads((Path.home()/'.config/fazilet-kairo/arch-art.json').read_text())[7]
 except (OSError,ValueError,IndexError):arch_gold='#d8b786'
 def emblem(widget,c):
  import cairo
  ww,hh=widget.get_allocation().width,widget.get_allocation().height;c.translate((ww-56)/2,(hh-56)/2);g=cairo.LinearGradient(3,48,50,7)
  palette=cfg.get('wheel_palette','Arch-Gold');stops={'Arch-Gold':[arch_gold,arch_gold],'Wüstengold':['#987148','#ffdfa1'],'Eisblau':['#5398cb','#c0ecff'],'Eigene Farbe':[cfg.get('wheel_color','#f1cf98')]*2}.get(palette,['#ff8269','#ffc75c','#94de8f','#5ed1e8','#978cf7','#f58cc9'])
  for t,color in enumerate(stops):
   rgba=Gdk.RGBA();rgba.parse(color);lift=.58 if more.get_state_flags() & Gtk.StateFlags.PRELIGHT else 0;g.add_color_stop_rgb(t/(len(stops)-1),*(n+(1-n)*lift for n in (rgba.red,rgba.green,rgba.blue)))
  c.set_source(g);c.set_line_width(5);c.set_line_cap(cairo.LINE_CAP_ROUND);c.move_to(28,10);c.line_to(28,46);c.move_to(10,28);c.line_to(46,28);c.stroke()
 def palette_menu(btn,event):
  if event.button!=3:return False
  menu=Gtk.Menu();btn._edit=menu
  def select(_,key):
   if key=='Eigene Farbe':
    dlg=Gtk.ColorChooserDialog(title='Farbe des Plus',transient_for=w);ans=dlg.run();color=dlg.get_rgba();dlg.destroy()
    if ans!=Gtk.ResponseType.OK:return
    cfg['wheel_color']='#'+''.join(f'{round(n*255):02x}' for n in (color.red,color.green,color.blue))
   cfg['wheel_palette']=key;write(pref,cfg);logo.queue_draw()
  for key in ('Arch-Gold','Regenbogen','Wüstengold','Eisblau','Eigene Farbe'):
   item=Gtk.MenuItem(label=key);item.connect('activate',select,key);menu.append(item)
  menu.show_all();menu.popup_at_pointer(event);return True
 more.connect('button-press-event',palette_menu)
 more.connect('state-flags-changed',lambda *_:logo.queue_draw());logo.connect('draw',emblem);more.add(logo);canvas.put(more,int(mid-40),int(mid-12-40));css=Gtk.CssProvider();css.load_from_data(b'#rad-mitte,.role,.app-tile,#rad-mitte:hover,.role:focus,.role:hover,.app-tile:hover,.app-tile:focus {background-image:none;background-color:#000;color:#f3dfbd;border:1px solid #916f4d;} #rad-mitte {border-radius:50%;box-shadow:none;background-color:#000;border-color:#d8b786;} #rad-mitte:hover {background-color:#392b19;border-color:#fff0ce;} .role,.app-tile {border-radius:14px;} .role:focus,.role:hover,.app-tile:hover,.app-tile:focus {border-color:#ffe1ac;} .role label,.role:focus label,.app-tile label {background:transparent;color:#f3dfbd;}');Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,710);canvas.set_focus_chain(buttons+[more]);w.show_all();stack.set_visible_child_name('ring');(first or more).grab_focus();w.present()
 # Shape only the foreground on X11: even without a compositor the real logo
 # shows through the ring. Search mode restores the normal rectangular window.
 def shape(*_):
  import cairo
  if not w.get_realized():return
  if stack.get_visible_child_name()!='ring':w.shape_combine_region(None);return
  surf=cairo.ImageSurface(cairo.FORMAT_A1,w.get_allocated_width(),w.get_allocated_height());c=cairo.Context(surf);c.set_line_width(3)
  for rad in (r,):c.arc(mid,mid-12,rad,0,2*math.pi);c.stroke()
  for child in canvas.get_children():
   if child is disk:continue
   b=child.get_allocation()
   if child is more:c.arc(b.x+b.width/2,b.y+b.height/2,min(b.width,b.height)/2,0,2*math.pi);c.fill();continue
   c.rectangle(b.x-4,b.y-4,b.width+8,b.height+8);c.fill()
  w.shape_combine_region(Gdk.cairo_region_create_from_surface(surf))
 w.connect('size-allocate',shape);stack.connect('notify::visible-child-name',shape);GLib.idle_add(shape)
 import time
 began=time.monotonic()
 def expand():
  if not w.get_mapped():return False
  t=min(1,(time.monotonic()-began)/.26);rr=r*(.38+.62*(1-(1-t)**3))
  for i,button in enumerate(buttons):
   angle=-math.pi/2+i*math.pi/3;canvas.move(button,int(mid+rr*math.cos(angle)-75),int(mid-12+rr*math.sin(angle)-38))
  GLib.idle_add(shape);return t<1
 expand();GLib.timeout_add(16,expand)
 def align():
  if not w.get_mapped():return False
  try:
   import json
   _,cx,cy,*_=json.loads((Path.home()/'.config/fazilet-kairo/arch-art.json').read_text());g=Gdk.Display.get_default().get_primary_monitor().get_geometry();w.move(round(g.x+cx-mid),round(g.y+cy-mid+12))
  except (OSError,TypeError,ValueError,AttributeError):
   g=Gdk.Display.get_default().get_monitor(0).get_geometry();w.move(g.x+(g.width-size)//2,g.y+(g.height-size)//2)
  return False
 GLib.idle_add(align);GLib.timeout_add(150,align)
 def outside():
  if not w.get_mapped():return False
  display=Gdk.Display.get_default();pointer=display.get_default_seat().get_pointer();root=Gdk.get_default_root_window();_,px,py,mask=root.get_device_position(pointer);wx,wy=w.get_position();ww,wh=w.get_size()
  if mask&Gdk.ModifierType.BUTTON1_MASK and not(wx<=px<wx+ww and wy<=py<wy+wh) and not any(getattr(button,'_edit',None) and button._edit.get_visible() for button in buttons+[more]) and not any(isinstance(t,Gtk.ColorChooserDialog) and t.get_visible() for t in Gtk.Window.list_toplevels()):w.destroy();return False
  return True
 disk.add_events(Gdk.EventMask.BUTTON_PRESS_MASK);disk.connect('button-press-event',lambda _,e:(w.destroy() or True) if e.button==1 else False);GLib.timeout_add(30000,lambda:(w.destroy(),False)[1]);GLib.timeout_add(35,outside);return w
class Foreground:
 def __init__(self):
  self.handle=Wnck.Handle.new(Wnck.ClientType.PAGER);self.s=self.handle.get_default_screen();self.s.force_update();assert (self.s.get_window_manager_name() or '').lower()=='bspwm','Requires bspwm; no other session modified';self.last=None;self.bounds=(Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)).get_workarea();self.windows=[]
  for name in ['status','tasks']:
   w=shellwindow('Desert Matrix '+name,Gdk.WindowTypeHint.DOCK);w.set_accept_focus(False);w.set_focus_on_map(False);w.stick();box=Gtk.Box(spacing=3,margin=3);w.add(box);setattr(self,name,box);self.windows.append(w)
  from events import Controller
  self.alerts=Controller();GLib.timeout_add_seconds(4,self.alerts.tick)
  from practice import read
  self.prefpath=Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))/'desert-matrix-v6/layout.json';self.pref=read(self.prefpath);self.refresh();GLib.timeout_add(400,self.refresh)
 def refresh(self):
  win=[w for w in self.s.get_windows() if not w.is_skip_tasklist() and w.get_window_type() in (Wnck.WindowType.NORMAL,Wnck.WindowType.DIALOG)];active=self.s.get_active_window();ws=self.s.get_active_workspace();spaces=self.s.get_workspaces();key=([(w.get_xid(),w.get_name(),w.get_workspace().get_number() if w.get_workspace() else -1) for w in win],active.get_xid() if active else 0,ws.get_number() if ws else -1,len(spaces));
  if self.last==key or getattr(self,'choosing',False):return True
  self.last=key
  for box in (self.status,self.tasks):
   for c in box.get_children():c.destroy()
  opener=action('◈',lambda:subprocess.Popen([sys.executable,__file__,'wheel']));opener.set_tooltip_text('Arch wheel');self.status.add(opener)
  for s in spaces[:20]:
   b=action(str(s.get_number()+1).translate(str.maketrans('0123456789','٠١٢٣٤٥٦٧٨٩')),lambda s=s:s.activate(Gtk.get_current_event_time()));self.status.add(b)
   if ws and s.get_number()==ws.get_number():b.set_state_flags(Gtk.StateFlags.CHECKED,False)
  info=action('◌',self.details);info.set_tooltip_text('System and agent status');self.status.add(info);info.connect('button-press-event',lambda b,e:(self.layout() or True) if e.button==3 else False)
  groups={}
  for w in win:
   group=w.get_class_group();key=(group.get_id() if group else None) or w.get_class_group_name() or str(w.get_xid());groups.setdefault(key,[]).append(w)
  for members in groups.values():
   w=members[0];name=w.get_class_group_name() or 'Window';name='Terminal' if name.lower() in ('xterm','alacritty','xfce4-terminal') else name
   b=Gtk.Button(label=name+(f'  ·  {len(members)}' if len(members)>1 else ''));b.get_style_context().add_class('task');b.set_size_request(-1,42);self.tasks.add(b)
   b.connect('clicked',lambda b,ms=members,n=name:self.choose(b,ms,n));b.connect('button-press-event',lambda b,e,ms=members:self.menu(b,e,ms[0]) if len(ms)==1 else False)
   if active and any(x.get_xid()==active.get_xid() for x in members):b.set_state_flags(Gtk.StateFlags.CHECKED,False)
  # Honor existing full-width panels even if the WM omits _NET_WORKAREA.
  m=(Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)).get_geometry();top,bottom=m.y,m.y+m.height
  for panel in self.s.get_windows():
   if panel.get_window_type()!=Wnck.WindowType.DOCK:continue
   x,y,ww,hh=panel.get_geometry()
   if ww<m.width*.8 or hh>m.height*.15:continue
   if y<=m.y+3:top=max(top,y+hh)
   if y+hh>=m.y+m.height-3:bottom=min(bottom,y)
  top=max(top,m.y+int(os.environ.get('DM_EXISTING_TOP',0)));bottom=min(bottom,m.y+m.height-int(os.environ.get('DM_EXISTING_BOTTOM',0)));top+=int(self.pref.get('top',2));bottom-=int(self.pref.get('bottom',6))
  for i,ww in enumerate(self.windows):
   if i==1 and not win:ww.hide();continue
   ww.show_all();size=ww.get_child().get_preferred_size()[1];ww.resize(size.width,size.height);ww.move(self.bounds.x+(self.bounds.width-size.width)//2,top+2 if i==0 else bottom-size.height-6)
  return True
 def choose(self,b,members,name):
  def focus(w):cmd('bspc','node',hex(w.get_xid()),'-g','hidden=off','-f')
  if len(members)==1:focus(members[0]);return
  m=Gtk.Menu();b._menu=m;self.choosing=True
  def end(*_):self.choosing=False
  m.connect('deactivate',end);m.connect('destroy',end)
  title=Gtk.MenuItem(label='OPEN WINDOWS  /  '+name);title.set_sensitive(False);m.append(title)
  for win in members:
   ws=win.get_workspace();where='Workspace '+str(ws.get_number()+1) if ws else 'All workspaces';title=win.get_name() or name
   row=Gtk.MenuItem(label=title[:52]+'    ·    '+where);row.set_tooltip_text(title);row.connect('activate',lambda _,w=win:focus(w));m.append(row)
  hint=Gtk.MenuItem(label='↑ ↓  Select     Enter  Open     Esc  Back');hint.set_sensitive(False);m.append(hint);m.show_all();m.popup_at_widget(b,Gdk.Gravity.NORTH,Gdk.Gravity.SOUTH,None);m.select_first(True)
 def menu(self,b,e,w):
  if e.button!=3:return False
  items=[('Restore',lambda:cmd('bspc','node',hex(w.get_xid()),'-g','hidden=off','-f')),('Minimize',lambda:cmd('bspc','node',hex(w.get_xid()),'-g','hidden=on'))]+[('Move → '+str(s.get_number()+1),lambda s=s:w.move_to_workspace(s)) for s in self.s.get_workspaces()]+[('Close window',lambda:w.close(Gtk.get_current_event_time()))];pop(b,items);return True
 def layout(self):
  from practice import write
  old=dict(self.pref);d=Gtk.Dialog(title='Layout · Preview');d.add_button('Cancel',Gtk.ResponseType.CANCEL);d.add_button('Apply',Gtk.ResponseType.OK);box=d.get_content_area()
  for name,default in [('top',2),('bottom',6)]:
   box.add(Gtk.Label(label=name.title()+' margin'));s=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,140,2);s.set_size_request(300,40);s.set_value(old.get(name,default));box.add(s)
   def change(sl,k=name):self.pref[k]=int(sl.get_value());self.last=None;self.refresh()
   s.connect('value-changed',change)
  d.show_all();ans=d.run();d.destroy()
  if ans==Gtk.ResponseType.OK:write(self.prefpath,self.pref)
  else:self.pref=old
  self.last=None;self.refresh()
 def details(self):
  d=Gtk.Dialog(title='System · Desert Matrix');d.add_button('Close',Gtk.ResponseType.CLOSE);mem=dict((l.split(':',1)[0],l.split(':',1)[1].strip()) for l in Path('/proc/meminfo').read_text().splitlines());d.get_content_area().add(Gtk.Label(label=f'Load (1 min): {os.getloadavg()[0]:.2f}\nAvailable RAM: {mem["MemAvailable"]}\nAgent jobs: No registered source',margin=18));d.get_content_area().add(action('Prayer notifications / Adhan',self.alerts.settings));d.get_content_area().add(action('Edit layout',self.layout));d.connect('response',lambda *_:d.destroy());d.show_all()
if __name__=='__main__':
 if not Gtk.init_check()[0]:sys.exit('No graphical display')
 css=Gtk.CssProvider();css.load_from_data(CSS);Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
 if sys.argv[1:]==['wheel']:ui=wheel()
 elif not sys.argv[1:]:
  import fcntl
  directory=Path(os.environ.get('XDG_RUNTIME_DIR',Path.home()/'.cache/desert-matrix-runtime'));directory.mkdir(mode=0o700,parents=True,exist_ok=True);lock=(directory/'desert-matrix-foreground.lock').open('a');
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:sys.exit('Foreground is already running')
  ui=Foreground()
 else:sys.exit('usage: foreground.py [wheel]')
 GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,lambda:(Gtk.main_quit(),False)[1]);Gtk.main()
