import ast,colorsys,hashlib,json,math,os,random,sys,tempfile
from pathlib import Path
from normal import settings
import cairo
D=Path(__file__).resolve().parent;h=Path.home();d=settings();src=(D.parents[1]/'app/view.py').read_text();fn=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='arch_outline');exec(compile(ast.Module(body=[fn],type_ignores=[]),'arch_outline','exec'));key=hashlib.sha256((json.dumps(d)+ast.dump(fn)+'black-v5').encode()).hexdigest()[:16];cache=h/'.cache/desert-terminal-art'/key;cache.mkdir(parents=True,exist_ok=True)
def frame(i,small):
 S=({'Normal':156,'Klein':118,'Groß':190} if small else {'Normal':440,'Klein':320,'Groß':570})[d['Logo']];im=cairo.ImageSurface(cairo.FORMAT_ARGB32,S,S);c=cairo.Context(im);c.scale(S,S);c.set_source_rgba(0,0,0,0 if small else 1);c.paint();c.select_font_face('DejaVu Sans Mono',0,1);digits='0123456789٠١٢٣٤٥٦٧٨٩';rng=random.Random(1729);density={'Aus':0,'Leicht':8,'Normal':17,'Dicht':29}[d['Regen']];c.set_font_size(.025)
 for j in range(0 if small else density):
  x=rng.random();y=(rng.random()+i/16)%1
  for l in range(6):c.set_source_rgb(.21-l*.022,.16-l*.017,.09-l*.009);c.move_to(x,(y-l*.032)%1);c.show_text(digits[(j+l+i)%20])
 arch_outline(c);c.clip();N=36 if small else 72;cols=[colorsys.hsv_to_rgb((i/16+j/N*.35)%1,.59,1) if d['Farbe']=='Regenbogen' else ((.94,.78,.54) if d['Farbe']=='Gold' else (.56,.82,1)) for j in range(N)];c.set_font_size(1.7/N)
 for j,rgb in enumerate(cols):
  for row in range(round(N*.7)):
   x=j/N;y=(row+.9)/(N*.7)
   if not c.in_clip(x,y) and not c.in_clip(x+.6/N,y-.7/N):continue
   v=(.78+.22*((row*7+j*3)%10)/9)*(1 if small else .46);c.set_source_rgb(*(k*v for k in rgb));c.move_to(x,y);c.show_text(digits[(j*17+row*23+i)%20])
 out=cache/('mark.png' if small else f'f{i:02}.png');f=tempfile.NamedTemporaryFile(dir=cache,delete=False);f.close();im.write_to_png(f.name);os.replace(f.name,out)
count=16 if d['Modus']=='Animiert' else 1
if d['Modus']!='Aus':
 for i in range(count):
  if not (cache/f'f{i:02}.png').exists():frame(i,False)
 if not (cache/'mark.png').exists():frame(0,True)
if '--prepare' not in sys.argv:
 env=os.environ.copy();env.update(DM_DETAIL_MARK=str(cache/'mark.png') if d['Modus']!='Aus' else '-',DM_DETAIL_FRAMES=str(cache),DM_DETAIL_N=str(count if d['Modus']!='Aus' else 0),DM_DETAIL_RATE=str({'Langsam':.5,'Normal':.27,'Schnell':.16}[d['Tempo']]));args=['/usr/bin/kitty','-o','background=#000000','-o','foreground=#f3dfbd','-o','cursor=#f1cf98','-o','selection_background=#d8b786','-o','selection_foreground=#000000','-o','map ctrl+shift+v paste_from_clipboard','-o','background_opacity=1','-o','background_image_layout=centered'];
 if d['Modus']!='Aus':args+=['-o','background_image='+str(cache/'f00.png'),'-o','watcher='+str(D/'native_watcher.py')];
 os.execve(args[0],args,env)
