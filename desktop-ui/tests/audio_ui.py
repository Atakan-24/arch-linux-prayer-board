"""Use a disposable HOME, read-only local recordings and null audio. No personal writes."""
import os,sys,time,tempfile,subprocess as sp,json
from pathlib import Path
assert os.environ['DESERT_MATRIX_ISOLATED']=='1'
root=Path(__file__).resolve().parents[1];home=Path(tempfile.mkdtemp());os.environ.update(HOME=str(home),XDG_STATE_HOME=str(home/'state'),DISPLAY=':84',DM_AUDIO_DIR='/recordings');bin=home/'bin';bin.mkdir();player=bin/'mpv';player.write_text('#!/bin/sh\nexec /usr/bin/mpv --ao=null "$@"\n');player.chmod(0o700);os.environ['PATH']=str(bin)+':'+os.environ['PATH'];v=sp.Popen(['Xvfb',':84','-screen','0','1600x900x24','-nolisten','tcp']);time.sleep(.35)
import importlib
# GTK application automation: real widgets, real mpv, real recorded timings.
import gi;gi.require_version('Gtk','3.0');from gi.repository import Gtk,GLib
sys.path.insert(0,str(root));import practice
failure=[];counts=[0];start=time.monotonic()
def step():
 try:
  win=next((w for w in Gtk.Window.list_toplevels() if w.get_title()=='Desert Matrix · Quran practice'),None)
  if not win:assert time.monotonic()-start<10;return True
  def allw(w):
   yield w
   for c in w.get_children() if isinstance(w,Gtk.Container) else []:yield from allw(c)
  widgets=list(allw(win));buttons={w.get_label():w for w in widgets if isinstance(w,Gtk.Button)};spins=[w for w in widgets if isinstance(w,Gtk.SpinButton)];text=' | '.join(w.get_text() for w in widgets if isinstance(w,Gtk.Label));
  if counts[0]==0:
   assert not spins[0].get_mapped();buttons['Setup'].clicked();assert spins[0].get_mapped();spins[0].set_value(2);spins[1].set_value(2);buttons['Setup'].clicked();buttons['Play'].clicked();counts[0]=1
  elif counts[0]==1:
   label=next(w for w in widgets if w.get_name()=='ayah');assert label.get_layout().get_unknown_glyphs_count()==0,'Incomplete Arabic font';
   assert 'Ayah 2' in text;assert any(w.get_name()=='ayah' and len(w.get_text())>3 for w in widgets if isinstance(w,Gtk.Label));buttons['Pause'].clicked();assert buttons['Pause'].get_label()=='Resume';buttons['Pause'].clicked();buttons['Hide text'].clicked();assert any(w.get_text()=='•••' for w in widgets if isinstance(w,Gtk.Label));buttons['Hide text'].clicked();sp.run(['import','-window','root','/artifacts/practice.png'],check=True);counts[0]=2
  elif 'Practice complete' in text:
   state=json.loads((home/'state/desert-matrix/practice.json').read_text());assert state['rounds']['112:2:2:1']==1;assert not state.get('learned');win.destroy();return False
  assert time.monotonic()-start<15,text;return True
 except BaseException as exc:
  failure.append(exc);[w.destroy() for w in Gtk.Window.list_toplevels()];return False
GLib.timeout_add(250,step)
try:practice.gui();assert counts[0]==2 and not failure,repr(failure);print('PASS actual practice controls, 112:2, real local audio decoded to null, round persisted, not marked learned')
finally:v.terminate();v.wait()
