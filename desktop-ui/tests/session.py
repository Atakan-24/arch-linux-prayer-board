"""Isolated X11 real-window acceptance for the V6 foreground."""
import os,sys,subprocess as sp,time,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def out(*args): return sp.run(args,capture_output=True,text=True).stdout.strip()
def wait(f):
 for i in range(80):
  if result:=f():return result
  time.sleep(.09)
 raise AssertionError('Missing expected window or action: '+str(f.__code__.co_firstlineno))
def window(title):return out('xdotool','search','--onlyvisible','--name','^'+title+'$').splitlines()
assert os.environ.get('DESERT_MATRIX_ISOLATED')=='1' and (ROOT/'foreground.py').is_file(), 'V6 foreground not built'
with tempfile.TemporaryDirectory() as d:
 os.environ.update(HOME=d,DISPLAY=':87',XDG_DATA_HOME=d+'/data',XDG_CONFIG_HOME=d+'/config',XDG_SESSION_TYPE='x11',SHELL='/bin/sh');proc=[]
 def start(*a):p=sp.Popen(a);proc.append(p);return p
 try:
  start('Xvfb',':87','-screen','0','1600x900x24','-nolisten','tcp');wait(lambda:sp.run(['xprop','-root'],capture_output=True).returncode==0);cfg=Path(d)/'bspwmrc';cfg.write_text('#!/bin/sh\nbspc monitor -d 1 2 3\n');cfg.chmod(0o700);start('bspwm','-c',str(cfg));wait(lambda:len(out('bspc','query','-D').splitlines())==3)
  apps=Path(d)/'data/applications';apps.mkdir(parents=True);(apps/'com.nousresearch.hermes.desktop').write_text('[Desktop Entry]\nType=Application\nName=Hermes fixture\nExec=xterm -title V6Target\nIcon=utilities-terminal\n');start(sys.executable,str(ROOT/'foreground.py'));wait(lambda:window('Desert Matrix status'));wheel=start(sys.executable,str(ROOT/'foreground.py'),'wheel');wait(lambda:window('Arch wheel'));out('import','-window','root','/artifacts/wheel.png');out('xdotool','key','Return');wait(lambda:window('V6Target'));wait(lambda:window('Desert Matrix tasks'));out('import','-window','root','/artifacts/tasks.png');out('bspc','desktop','-f','next');w=window('Desert Matrix tasks')[0];out('xdotool','mousemove','--window',w,'22','22','click','1');wait(lambda:out('xdotool','getwindowfocus')==window('V6Target')[0] if window('V6Target') else False);start(sys.executable,str(ROOT/'foreground.py'),'wheel');wait(lambda:window('Arch wheel'));out('xdotool','key','Escape');wait(lambda:not window('Arch wheel'));assert window('V6Target');print('PASS wheel Enter launches GIO entry, task-only dock restores same window across workspaces, Escape does not close application')
  target=out('xdotool','getwindowfocus');out('bspc','desktop','-f','next');start('xterm','-title','Second console');wait(lambda:window('Second console'));time.sleep(.8);w=window('Desert Matrix tasks')[0];out('xdotool','mousemove','--window',w,'22','22','click','1');time.sleep(.4);out('import','-window','root','/artifacts/chooser.png');out('xdotool','key','Escape');assert out('xdotool','getwindowfocus')==window('Second console')[0];out('xdotool','click','1');time.sleep(.3);out('xdotool','key','Home','Return');wait(lambda:out('xdotool','getwindowfocus')==target);start(sys.executable,str(ROOT/'foreground.py'),'wheel');wait(lambda:window('Arch wheel'));out('xdotool','key','1');wait(lambda:len(window('V6Target'))==2);print('PASS A numeric direct launch; B grouped windows, Escape, title/workspace choice restores target')
 finally:
  for p in reversed(proc):
   if p.poll() is None:p.terminate()
  for p in proc:
   try:p.wait(timeout=2)
   except sp.TimeoutExpired:p.kill()
