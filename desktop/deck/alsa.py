"""ALSA mixer through ctypes, used when neither PipeWire nor PulseAudio runs."""
import ctypes as C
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
