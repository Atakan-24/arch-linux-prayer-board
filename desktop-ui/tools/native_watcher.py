import os
from kitty.fast_data_types import add_timer,remove_timer
from pathlib import Path
timers={}
def on_resize(boss,window,data):
 wid=window.os_window_id;n=int(os.environ.get('DM_DETAIL_N','0'))
 if wid in timers or n<2:return
 idx=[0];folder=Path(os.environ['DM_DETAIL_FRAMES'])
 def advance(_):
  if not window.is_focused:return
  idx[0]=(idx[0]+1)%n;boss.set_background_image(str(folder/f'f{idx[0]:02}.png'),(wid,),False,'centered')
 timers[wid]=add_timer(advance,float(os.environ['DM_DETAIL_RATE']),True)
def on_close(boss,window,data):
 timer=timers.pop(window.os_window_id,None)
 if timer is not None:remove_timer(timer)
