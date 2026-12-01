"""Owned per-user V6 entry points and reversible board click binding. No startup edits."""
import os,json,sys,hashlib,tempfile,shutil
from pathlib import Path
H=Path.home();X=Path(os.environ.get('XDG_DATA_HOME',H/'.local/share'));A=X/'applications';D=X/'desert-matrix-v6';B=Path(os.environ.get('XDG_CONFIG_HOME',H/'.config'))/'fazilet-kairo/logo-launch.json';snapshot=D/'change.json';SRC=Path(__file__).resolve().parent
FILES=('launchpad.py','foreground.py','practice.py','board_state.py','events.py');defhash=lambda b:hashlib.sha256(b).hexdigest()
def atomic(p,b):
 with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:f.write(b);f.flush();os.fsync(f.fileno())
 os.replace(f.name,p)
def contents():
 result={D/n:(SRC/n).read_bytes() for n in FILES}
 def desktop(id,name,argv,icon):
  from shlex import quote
  if any(any(c in str(a) for c in '\n\r%"`$\\') for a in argv):raise ValueError('Unsupported path in desktop entry')
  cmd=' '.join('"'+str(a)+'"' for a in argv);result[A/(id+'.desktop')]=f'[Desktop Entry]\nType=Application\nName={name}\nExec={cmd}\nIcon={icon}\nCategories=Utility;\nTerminal=false\n'.encode()
 for id,name,cmd,icon in [('wheel','Desert Matrix · Arch wheel',['foreground.py','wheel'],'start-here'),('foreground','Desert Matrix · Workspace and dock',['foreground.py'],'preferences-desktop'),('prayer','Desert Matrix · Quran & prayer',['board_state.py'],'appointment-soon'),('practice','Desert Matrix · Verse practice',['practice.py'],'multimedia-player')]:desktop('desert-matrix-'+id,name,[sys.executable,"-B",D/cmd[0],*cmd[1:]],icon)
 codex=H/'.local/bin/codex';term=shutil.which('alacritty');
 if codex.is_file() and os.access(codex,os.X_OK) and term:desktop('desert-matrix-codex','Codex · Interactive terminal',[term,'-e',codex],'utilities-terminal')
 return result

def main(op):
 for p in [D,A,X,B.parent,B,snapshot]:
  if p.is_symlink():raise ValueError('Symlink refused: '+str(p))
 change=snapshot.exists()
 if op=='undo':
  if not change:raise ValueError('No owned activation')
  s=json.loads(snapshot.read_text());paths=[Path(k) for k in s['owned']];allowed={D/n for n in FILES}|{A/('desert-matrix-'+n+'.desktop') for n in ['wheel','foreground','prayer','practice','codex']};assert set(paths)<=allowed
  for p in paths:
   if p.is_symlink() or defhash(p.read_bytes())!=s['owned'][str(p)]:raise ValueError('Changed after activation; not removing '+str(p))
  if B.read_bytes().hex()!=s['after']:raise ValueError('Logo action changed subsequently. Not overwriting it.')
  atomic(B,bytes.fromhex(s['before']));[p.unlink() for p in paths];snapshot.unlink();
  if not any(D.iterdir()):D.rmdir()
  print('Original click binding restored, owned entry points removed');return
 if op not in ('preview','apply'):raise ValueError('Use preview, apply or undo')
 if change or D.exists():raise ValueError('Existing activation or path; refusing overwrite')
 before=B.read_bytes();v=json.loads(before);assert isinstance(v,dict) and all(k in v for k in ('mode','command','app'));v.update(mode=3,app='desert-matrix-wheel.desktop',command='');after=json.dumps(v).encode();files=contents()
 for p in files:
  if p.exists() or p.is_symlink():raise ValueError('Collision: '+str(p))
 print('Logo → Arch wheel. Foreground and practice opt-in. No autostart, panel, background, or power edits.');print('\n'.join(map(str,files)))
 if op=='preview':return
 D.mkdir(mode=0o700,parents=True);A.mkdir(parents=True,exist_ok=True);created=[]
 try:
  for p,b in files.items():
   with p.open('xb') as f:created.append(p);f.write(b)
  if B.read_bytes()!=before:raise ValueError('Logo binding changed during preview')
  atomic(snapshot,json.dumps(dict(before=before.hex(),after=after.hex(),owned={str(p):defhash(b) for p,b in files.items()})).encode());atomic(B,after)
 except BaseException:
  if B.read_bytes()==after:atomic(B,before)
  for p in created:p.unlink(missing_ok=True)
  snapshot.unlink(missing_ok=True);D.rmdir();raise
if __name__=='__main__':main(sys.argv[1])
