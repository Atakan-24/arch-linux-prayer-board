"""Desert Matrix V6: an optional foreground for the existing board on bspwm."""
import math, os, sys, subprocess, signal, shutil
from pathlib import Path
from launchpad import Gtk,Gdk,Gio,GLib,catalog
import gi
gi.require_version('Wnck','3.0')
from gi.repository import Wnck
ROLES=[('Hermes','user-available-symbolic',['com.nousresearch.hermes.desktop']),('Codex','applications-development-symbolic',['desert-matrix-codex.desktop','codex.desktop','com.openai.codex.desktop']),('Terminal','utilities-terminal-symbolic',['gold-terminal.desktop','xfce4-terminal.desktop','xterm.desktop']),('Browser','web-browser-symbolic',['firefox.desktop','chromium.desktop']),('Files','folder-symbolic',['thunar.desktop','org.gnome.Nautilus.desktop']),('Quran & Prayer','accessories-dictionary-symbolic',['desert-matrix-prayer.desktop','gebetszeiten-kairo.desktop','arch-prayer-board.desktop'])]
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
 apps=catalog();w=shellwindow('Arch wheel',Gdk.WindowTypeHint.DIALOG);w.set_position(Gtk.WindowPosition.CENTER_ALWAYS);w.connect('destroy',lambda *_:Gtk.main_quit());w.connect('key-press-event',lambda _,e:(w.destroy() or True) if e.keyval==Gdk.KEY_Escape else False)
 stack=Gtk.Stack();w.add(stack);canvas=Gtk.Fixed();stack.add_named(canvas,'ring');size=min(600,Gdk.Screen.get_default().get_height()-64,Gdk.Screen.get_default().get_width()-32);canvas.set_size_request(size,size);mid=size/2;r=size*.34
 disk=Gtk.DrawingArea();disk.set_size_request(size,size);canvas.put(disk,0,0)
 def draw(_,c):
  for radius in (r,):c.set_source_rgb(.67,.53,.34);c.set_line_width(1.8);c.arc(mid,mid-12,radius,0,2*math.pi);c.stroke()
 disk.connect('draw',draw);first=None;buttons=[]
 for i,(label,icon,keys) in enumerate(ROLES):
  found=next((apps[k] for k in keys if k in apps),None);b=Gtk.Button(label=f'{i+1:02}   {label}');b.get_style_context().add_class('role');buttons.append(b);b.set_size_request(142,50);b.get_accessible().set_name(label);b.set_sensitive(bool(found));b.set_tooltip_text(found.get_display_name() if found else label+' · Not installed');b.connect('clicked',lambda _,app=found:launch(app,w));a=-math.pi/2+i*math.pi/3;canvas.put(b,int(mid+r*math.cos(a)-71),int(mid-12+r*math.sin(a)-25));first=first or (b if found else None)
 body=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6,margin=12);stack.add_named(body,'search');entry=Gtk.SearchEntry(placeholder_text='Search installed applications');body.pack_start(entry,False,False,0);scroll=Gtk.ScrolledWindow();rows=Gtk.Box(orientation=Gtk.Orientation.VERTICAL);scroll.add(rows);body.pack_start(scroll,True,True,0)
 def filter_apps(*_):
  for c in rows.get_children():c.destroy()
  for app in apps.values():
   if entry.get_text().casefold() in app.get_display_name().casefold():rows.pack_start(action(app.get_display_name(),lambda a=app:launch(a,w)),False,False,0)
  rows.show_all()
 def shortcut(_,e):
  if stack.get_visible_child_name()!='ring':return False
  key=Gdk.keyval_name(e.keyval) or '';key=key.removeprefix('KP_')
  if key not in ('1','2','3','4','5','6'):return False
  b=buttons[int(key)-1]
  if b.get_sensitive():b.clicked()
  return True
 w.connect('key-press-event',shortcut);canvas.set_focus_chain(buttons);
 entry.connect('search-changed',filter_apps);entry.connect('activate',lambda *_:rows.get_children() and rows.get_children()[0].clicked());body.pack_end(action('← Arch wheel',lambda:stack.set_visible_child_name('ring')),False,False,0);filter_apps();more=action('＋ More apps',lambda:(stack.set_visible_child_name('search'),entry.grab_focus()));more.set_label('More apps   ·   Tab / Enter / Esc');canvas.put(more,int(mid-108),size-45);canvas.set_focus_chain(buttons+[more]);w.show_all();stack.set_visible_child_name('ring');(first or more).grab_focus();w.present()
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
   b=child.get_allocation();c.rectangle(b.x-4,b.y-4,b.width+8,b.height+8);c.fill()
  w.shape_combine_region(Gdk.cairo_region_create_from_surface(surf))
 w.connect('size-allocate',shape);stack.connect('notify::visible-child-name',shape);GLib.idle_add(shape);return w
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
