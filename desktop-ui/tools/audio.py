import ctypes as C,sys
from ctypes import c_void_p as P,c_long as L,c_int as I,byref
A=C.CDLL('libasound.so.2');mix=P()
def bind(n,res,*args):
 f=getattr(A,'snd_mixer_'+n);f.restype=res;f.argtypes=args;return f
op=bind('open',I,C.POINTER(P),I);attach=bind('attach',I,P,C.c_char_p);reg=bind('selem_register',I,P,P,P);load=bind('load',I,P);first=bind('first_elem',P,P);nxt=bind('elem_next',P,P);name=bind('selem_get_name',C.c_char_p,P)
def controls():
 if op(byref(mix),0)<0 or attach(mix,b'hw:0')<0 or reg(mix,None,None)<0 or load(mix)<0:return []
 out=[];e=first(mix)
 while e:
  for side in ['playback','capture']:
   if bind('selem_has_'+side+'_volume',I,P)(e):
    lo=L();hi=L();bind('selem_get_'+side+'_volume_range',I,P,C.POINTER(L),C.POINTER(L))(e,byref(lo),byref(hi));get=bind('selem_get_'+side+'_volume',I,P,I,C.POINTER(L));v=L();
    if hi.value>lo.value and get(e,0,byref(v))==0:out.append((name(e).decode(),side,e,lo.value,hi.value,v.value))
  e=nxt(e)
 return out
if __name__=='__main__':
 rows=controls()
 if '--check' in sys.argv:print([(n,s,l,h) for n,s,e,l,h,v in rows]);sys.exit(not bool(rows))
 import gi;gi.require_version('Gtk','3.0');from gi.repository import Gtk,Gdk
 w=Gtk.Window(title='Desert Matrix · Audio');w.set_position(Gtk.WindowPosition.CENTER);box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8,margin=18);w.add(box);box.add(Gtk.Label(label='Audio · Beelink',xalign=0));preferred=[r for r in rows if r[0] in ('Master','Speaker','Headphone','PCM','Capture')];
 for n,side,e,lo,hi,val in preferred or rows:
  box.add(Gtk.Label(label={'Master':'Gesamtlautstärke','Speaker':'Lautsprecher','Headphone':'Kopfhörer','Capture':'Mikrofon'}.get(n,n),xalign=0));s=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1);s.set_size_request(330,32);s.set_digits(0);s.set_value(100*(val-lo)/(hi-lo));box.add(s);fn=bind('selem_set_'+side+'_volume_all',I,P,L);s.connect('value-changed',lambda slider,e=e,fn=fn,lo=lo,hi=hi:fn(e,round(lo+(hi-lo)*slider.get_value()/100)))
 if not rows:box.add(Gtk.Label(label='Kein Audioregler verfügbar.'))
 b=Gtk.Button(label='Schließen');b.connect('clicked',lambda *_:w.destroy());box.add(b);p=Gtk.CssProvider();p.load_from_data(b'window {background:#18130f;} label {color:#f1cf98;} highlight {background:#d4ad79;}');Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),p,650);w.connect('key-press-event',lambda _,e:(w.destroy() or True) if e.keyval==Gdk.KEY_Escape else False);w.connect('destroy',Gtk.main_quit);w.show_all();Gtk.main()
