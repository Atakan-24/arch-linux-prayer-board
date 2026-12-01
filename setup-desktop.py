"""Per-user installation. No root, startup edits, or changes to another desktop."""
from pathlib import Path
import sys,os,shutil,hashlib,json,tempfile
src=Path(__file__).resolve().parent; home=Path.home(); dest=home/'.local/share/desert-matrix-suite'; apps=home/'.local/share/applications'; snapshot=dest/'.installed.json'
def digest(b):return hashlib.sha256(b).hexdigest()
files={dest/p.relative_to(src):p.read_bytes() for folder in ('app','desktop-ui') for p in (src/folder).rglob('*') if p.is_file() and not p.is_symlink() and p.suffix in ('.py','.css','.json','.png','.ini') and 'tests' not in p.parts and not p.name.startswith('.')}
for key,title,cmd in [('desktop','Desert Matrix','desktop-ui/suite.py'),('wheel','Desert Matrix · App-Rad','desktop-ui/foreground.py'),('terminal','Desert Matrix · Terminal','desktop-ui/tools/native.py'),('wall','Desert Matrix · Hintergrund','app/view.py')]:
 path=str(dest/cmd);assert not any(c in path for c in '\n\r%"`$\\');arg={'wheel':' wheel','wall':' --wall'}.get(key,'');files[apps/('desert-suite-'+key+'.desktop')]=f'[Desktop Entry]\nType=Application\nName={title}\nExec=/usr/bin/python3 -B "{path}"{arg}\nIcon=applications-system\nTerminal=false\nCategories=Utility;\n'.encode()
mode=sys.argv[1:] or ['preview'];assert mode in (['apply'],['preview'],['undo']), 'Use preview, apply or undo'
if mode==['undo']:
 old=json.loads(snapshot.read_text()); assert set(old)==set(map(str,files)), 'Use the matching installer';assert all(not Path(p).is_symlink() and digest(Path(p).read_bytes())==h for p,h in old.items()),'Modified installation; nothing removed'
 for p in files:p.unlink()
 snapshot.unlink();print('Removed owned files; settings preserved.');
 for p in sorted([d for d in dest.rglob('*') if d.is_dir()]+[dest],key=lambda d:-len(d.parts)):
  if not any(p.iterdir()):p.rmdir()
else:
 for p in [dest,*files]:
  if p.exists() or p.is_symlink():sys.exit('Already exists; nothing replaced: '+str(p))
 print('Install in',dest,'and add four application entries. No panel, login, power or autostart settings replaced.')
 if mode==['apply']:
  if sys.platform!='linux' or os.getuid()==0:sys.exit('Run on Linux as your desktop user.')
  import gi,cairo
  for ns in ('Gtk','Wnck'):gi.require_version(ns,'3.0')
  made=[]
  try:
   for p,b in files.items():
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:made.append(p);f.write(b)
   with snapshot.open('x') as f:json.dump({str(p):digest(b) for p,b in files.items()},f)
  except BaseException:
   for p in made:p.unlink(missing_ok=True)
   raise
  print('Open Desert Matrix in the application menu.')
