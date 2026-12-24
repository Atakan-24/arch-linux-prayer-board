"""bspwm workspaces: workspaces.py add | remove"""
import sys,subprocess as s,fcntl,os
from pathlib import Path
lock=(Path(os.environ['XDG_RUNTIME_DIR'])/'dm-desktop-count.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX)
def get(*args):return s.check_output(['bspc',*args],text=True).splitlines()
m=get('query','-M','-m','focused')[0];names=get('query','-D','-m',m,'--names');ids=get('query','-D','-m',m);n=len(names)
if names!=list(map(str,range(1,n+1))):sys.exit('Workspaces that are not numbered stay as they are.')
if sys.argv[1]=='add' and n<10:get('monitor',m,'-a',str(n+1))
if sys.argv[1]=='remove' and n>1:
 if s.run(['bspc','query','-N','-d',ids[-1]],capture_output=True).stdout.strip():
  s.run(['notify-send','Workspace kept','The last workspace still has windows.']);sys.exit(0)
 get('desktop',ids[-1],'-r')
