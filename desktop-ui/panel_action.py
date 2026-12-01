"""Launch two optional independent Polybars, or dispatch a panel button."""
from pathlib import Path
import sys,subprocess as sp,os,signal
D=Path(__file__).resolve().parent;action=sys.argv[1];py=sys.executable
if action=='start':
 if sp.run(['bspc','query','-M'],stdout=sp.DEVNULL).returncode:sys.exit('Requires bspwm/X11')
 if sp.run(['pgrep','-u',str(os.getuid()),'-x','polybar'],stdout=sp.DEVNULL).returncode==0:sys.exit('Existing Polybar detected; not replacing it.')
 env=dict(os.environ,DM_SUITE=str(D));ps=[]
 def stop(*_):raise SystemExit
 signal.signal(signal.SIGTERM,stop)
 try:
  for n in ['top','bottom']:ps.append(sp.Popen(['polybar','-c',str(D/'tools/panels.ini'),n],env=env))
  ps[0].wait()
 finally:
  for p in ps:
   if p.poll() is None:p.terminate()
elif action=='prayer':
 sys.path.insert(0,str(D.parent/'app'));import data
 s=data.snapshot();print(' · '.join(str(x) for x in [s.get('next_label'),s.get('next_time')] if x) or 'Gebetstafel')
else:
 cmd={'power':[py,D/'suite.py'],'profile':[py,D/'suite.py'],'wheel':[py,D/'foreground.py','wheel'],'audio':[py,D/'tools/audio.py'],'wifi':[py,D/'tools/wifi.py'],'bluetooth':['blueman-manager'],'settings':[py,D/'suite.py'],'shot':[py,D/'tools/area.py'],'files':['thunar']}[action];os.execvp(cmd[0],list(map(str,cmd)))
