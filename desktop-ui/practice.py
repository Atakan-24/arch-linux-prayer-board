"""Private local verse practice. Reads existing recordings; no network or bundle of media."""
import json,os,signal,subprocess,tempfile,sys
from pathlib import Path

def selection(timing,text,sura,lo,hi):
 key=str(sura); verses=text.get(key,[]); spans={int(v['verse'])+1:v for v in timing.get(key,{}).get('verses',[])}
 if not 1<=lo<=hi<=len(verses) or not all(i in spans for i in range(lo,hi+1)):raise ValueError('Matching verse timing unavailable')
 result=[]
 for i in range(lo,hi+1):
  a,b=spans[i]['from'],spans[i]['to'];line=verses[i-1]
  # If validated segments overlap, finish at the next recording-derived onset.
  if i+1 in spans:b=min(b,spans[i+1]['from'])
  if not isinstance(line,str) or not line or not 0<=a<b or (result and a<result[-1][2]):raise ValueError('Inconsistent verse timing')
  result.append((i,a,b,line))
 return result

def read(p):return json.loads(p.read_text()) if p.exists() else {}
def write(p,v):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(mode='w',dir=p.parent,delete=False) as f:json.dump(v,f);f.flush();os.fsync(f.fileno())
 os.replace(f.name,p)
def gui():
 import gi;gi.require_version('Gtk','3.0');from gi.repository import Gtk,GLib,Gio,Gdk
 class App(Gtk.Application):
  def do_activate(self):
   if self.get_active_window():self.get_active_window().present();return
   self.w=Gtk.ApplicationWindow(application=self,title='Desert Matrix · Quran practice');self.w.set_type_hint(Gdk.WindowTypeHint.DIALOG);self.w.set_default_size(650,338);self.w.set_position(Gtk.WindowPosition.CENTER);v=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,margin=22);self.w.add(v);header=Gtk.Box(spacing=10);v.add(header);header.pack_start(Gtk.Label(label='QURAN PRACTICE',xalign=0),True,True,0);setup=Gtk.ToggleButton(label='Setup');header.pack_end(setup,False,False,0);setupbox=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6);v.add(setupbox);row=Gtk.Box(spacing=6);setupbox.add(row);self.heading=Gtk.Label(xalign=0);self.heading.set_name('heading');v.add(self.heading);self.summary=Gtk.Label(xalign=0);v.add(self.summary)
   self.root=Path(os.environ.get('DM_AUDIO_DIR',Path.home()/'.config/Hermes/plugin-files/data/audio-regler'));self.file=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'desert-matrix/practice.json';self.state=read(self.file);self.child=None;self.plan=[];self.hidden=False;self.paused=False;self.deadline=None;self.key=None;self.index=0;self.done=0
   self.text={k:[' '.join(w['ar'] for w in verse['words']) for verse in verses] for k,verses in read(self.root/'quran-words.json').items()};self.folder=Gtk.ComboBoxText();self.sura=Gtk.ComboBoxText();row.add(self.folder);row.add(self.sura)
   for k,name in [('alafasy-sync','Alafasy'),('fatih','Fatih'),('suren','Local reciter')]:
    if (self.root/k/'timing.json').is_file():self.folder.append(k,name)
   for k in sorted(self.text,key=int):self.sura.append(k,'Surah '+k)
   self.folder.set_active(0);self.sura.set_active(0);self.sura.set_active_id('112');self.lo,self.hi,self.goal,self.gap=[Gtk.SpinButton.new_with_range(1 if i<3 else 0,286 if i<2 else 100,1) for i in range(4)]
   opts=Gtk.Box(spacing=6);setupbox.add(opts)
   for title,obj in zip(['From','To','Rounds','Pause (s)'],[self.lo,self.hi,self.goal,self.gap]):opts.add(Gtk.Label(label=title));opts.add(obj)
   self.goal.set_value(1);self.gap.set_value(0);self.label=Gtk.Label(label='Ready');self.label.set_name('ayah');scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.NEVER);scroll.add(self.label);v.pack_start(scroll,True,True,0);self.info=Gtk.Label();transport=Gtk.Box(spacing=8);transport.set_halign(Gtk.Align.CENTER);v.add(transport);v.add(self.info)
   def button(label,cb):b=Gtk.Button(label=label);b.connect('clicked',lambda *_:cb());transport.add(b);return b
   self.primary=button('Play',lambda:self.pause() if self.plan else self.play());self.primary.set_name('primary');self.mask=button('Hide text',self.toggle);self.halt=button('Stop',self.stop);learn=Gtk.Button(label='Learned ✓ / –');learn.connect('clicked',lambda *_:self.mark());setupbox.pack_end(learn,False,False,0)
   self.w.connect('destroy',lambda *_:self.stop());self.mutable=[self.folder,self.sura,self.lo,self.hi,self.goal,self.gap];self.sura.connect('changed',lambda *_:self.range());self.range();
   for obj in [self.folder,self.sura]:obj.connect('changed',lambda *_:self.describe())
   for obj in [self.lo,self.hi,self.goal]:obj.connect('value-changed',lambda *_:self.describe())
   self.describe();setup.connect('toggled',lambda b:setupbox.set_visible(b.get_active()));css=Gtk.CssProvider();css.load_from_data(b'window { background:#15120f;color:#eddec2 } label {color:#eddec2} #ayah {font-family:Amiri,serif;font-size:42px} #heading {font:26px serif} #primary {background:#efd19e;color:#201a12} #primary label {color:#201a12} button {padding:6px 12px} button {background:#211c16;color:#eddec2;border-color:#856741}');Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,600);self.w.show_all();setupbox.hide();self.halt.set_sensitive(False);GLib.timeout_add(90,self.tick)
  def describe(self):
   sid=self.sura.get_active_id();self.heading.set_text('Al-Ikhlas' if sid=='112' else 'Surah '+(sid or '—'));self.summary.set_text(f"{self.folder.get_active_text() or 'No recording'}   ·   {sid or '—'}:{int(self.lo.get_value())}–{int(self.hi.get_value())}   ·   {int(self.goal.get_value())} round(s)")
  def range(self):
   n=len(self.text.get(self.sura.get_active_id(),[])) or 1
   for obj in (self.lo,self.hi):obj.set_range(1,n)
   self.lo.set_value(1);self.hi.set_value(n)
  def stop(self):
   self.plan=[];self.deadline=None
   if self.child and self.child.poll() is None:
    self.child.send_signal(signal.SIGCONT);self.child.terminate()
    try:self.child.wait(timeout=1)
    except subprocess.TimeoutExpired:self.child.kill();self.child.wait()
   self.child=None;self.paused=False;self.primary.set_label('Play');self.halt.set_sensitive(False);self.display()
   for obj in getattr(self,'mutable',[]):obj.set_sensitive(True)
  def toggle(self):self.hidden=not self.hidden;self.mask.set_label('Show text' if self.hidden else 'Hide text');self.display()
  def display(self):self.label.set_text('•••' if self.hidden else self.plan[self.index][3] if self.plan else 'Ready')
  def mark(self):
   sid=self.sura.get_active_id();m=self.state.setdefault('learned',{});m[sid]=not m.get(sid,False);write(self.file,self.state);self.info.set_text('Marked learned' if m[sid] else 'Not marked learned')
  def play(self):
   self.stop()
   try:
    sid=self.sura.get_active_id();f=self.folder.get_active_id();self.audio=self.root/f/(sid.zfill(3)+'.mp3');assert self.audio.is_file(),'Recording unavailable';lo,hi=[int(o.get_value()) for o in (self.lo,self.hi)];self.plan=selection(read(self.root/f/'timing.json'),self.text,int(sid),lo,hi);self.target=int(self.goal.get_value());self.key=f'{sid}:{lo}:{hi}:{self.target}';self.done=self.state.get('rounds',{}).get(self.key,0);self.done=self.done if self.done<self.target else 0;self.index=0
    for o in self.mutable:o.set_sensitive(False)
    self.primary.set_label('Pause');self.halt.set_sensitive(True);self.segment()
   except (TypeError,ValueError,OSError,AssertionError) as e:self.stop();self.info.set_text(str(e))
  def segment(self):
   i,a,b,_=self.plan[self.index];self.display();self.info.set_text(f'Ayah {i} / {len(self.text[self.sura.get_active_id()])}   ·   Round {self.done+1} of {self.target}');self.deadline=None;self.child=subprocess.Popen(['mpv','--no-config','--no-terminal','--no-video','--audio-display=no',f'--start={a/1000:.3f}',f'--end={b/1000:.3f}','--',str(self.audio)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  def pause(self):
   if self.child and self.child.poll() is None:self.paused=not self.paused;self.child.send_signal(signal.SIGSTOP if self.paused else signal.SIGCONT);self.primary.set_label('Resume' if self.paused else 'Pause')
   elif self.plan:self.paused=not self.paused;self.primary.set_label('Resume' if self.paused else 'Pause')
  def tick(self):
   import time
   if not self.plan or self.paused:return True
   if self.child and (rc:=self.child.poll()) is not None:
    self.child=None
    if rc:self.stop();self.info.set_text('Playback failed');return True
    self.index+=1
    if self.index==len(self.plan):
     self.index=0;self.done+=1;self.state.setdefault('rounds',{})[self.key]=self.done;write(self.file,self.state)
     if self.done>=self.target:self.stop();self.info.set_text('Practice complete');return True
    self.deadline=time.monotonic()+self.gap.get_value()
   if self.deadline is not None and time.monotonic()>=self.deadline:self.segment()
   return True
 return App(application_id='local.desertmatrix.Practice').run(sys.argv)
if __name__=='__main__':sys.exit(gui())
