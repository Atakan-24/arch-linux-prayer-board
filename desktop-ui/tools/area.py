#!/usr/bin/env python3
import os,subprocess as sp,tempfile,datetime,fcntl
from pathlib import Path
os.umask(0o077)
lock=open(Path(os.environ['XDG_RUNTIME_DIR'])/'dm-area-shot.lock','a')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit()
g=sp.run(['slop','-b','2','-c','0.85,0.72,0.53,1','-f','%g'],capture_output=True,text=True)
if g.returncode or not g.stdout.strip():raise SystemExit()
root=sp.check_output(['xdg-user-dir','PICTURES'],text=True).strip();folder=(Path(root) if root else Path.home()/'Pictures')/'Screenshots';folder.mkdir(parents=True,exist_ok=True)
with tempfile.NamedTemporaryFile(dir=folder,prefix='.aufnahme-',suffix='.png',delete=False) as f:tmp=Path(f.name)
try:
 sp.run(['maim','-u','-g',g.stdout.strip(),str(tmp)],check=True);dest=folder/('Screenshot-'+datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S-%f')+'.png');tmp.replace(dest)
 with dest.open('rb') as f:sp.run(['xclip','-selection','clipboard','-t','image/png','-i'],stdin=f,stdout=sp.DEVNULL,stderr=sp.DEVNULL,check=True,close_fds=True)
 sp.run(['notify-send','Bereichsfoto gespeichert und kopiert',dest.name],check=False,timeout=3)
finally:tmp.unlink(missing_ok=True)
