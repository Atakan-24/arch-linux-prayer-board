import colorsys,json,math,os,random,select,sys,tempfile,termios,time,subprocess
from pathlib import Path
P=Path.home()/'.config/gold-terminal/normal.json'
opts={'Modus':['Animiert','Standbild','Aus'],'Farbe':['Regenbogen','Gold','Eisblau'],'Regen':['Normal','Dicht','Leicht','Aus'],'Tempo':['Normal','Langsam','Schnell'],'Logo':['Normal','Groß','Klein'],'Dauer':['2 s','1 s','4 s']}
def settings():
 try:d=json.loads(P.read_text())
 except (ValueError,OSError):d={}
 return {k:d[k] if isinstance(d,dict) and d.get(k) in v else v[0] for k,v in opts.items()}
def menu():
 d=settings()
 def pick(label,vals):
  r=subprocess.run(['rofi','-dmenu','-no-custom','-p',label],input='\n'.join(vals),text=True,stdout=subprocess.PIPE);return r.stdout.strip() if r.returncode==0 else ''
 while True:
  items={f'{k} · {d[k]}':k for k in opts};k=items.get(pick('Terminal-Darstellung',items));
  if not k:return
  value=pick(k,opts[k]);
  if value in opts[k]:
   d[k]=value
   P.parent.mkdir(parents=True,exist_ok=True)
   with tempfile.NamedTemporaryFile('w',dir=P.parent,delete=False) as f:json.dump(d,f)
   os.replace(f.name,P)
def run():
 d=settings();fd=0
 if d['Modus']=='Aus' or not all(os.isatty(i) for i in (0,1)) or os.environ.get('TERM')=='dumb':return
 cols,lines=os.get_terminal_size();height=min(lines-4,{'Normal':11,'Groß':16,'Klein':7}[d['Logo']],(cols-4)//3)
 if height<5:return
 width=min(cols-2,max(height*3,74));left=max(0,(cols-width)//2);rng=random.Random(910);drops=[(rng.random(),rng.random(),rng.randrange(2,6)) for _ in range(width)];speed={'Normal':1,'Langsam':.55,'Schnell':1.8}[d['Tempo']];density={'Normal':.38,'Dicht':.7,'Leicht':.18,'Aus':0}[d['Regen']];duration=int(d['Dauer'][0]);old=termios.tcgetattr(fd);new=old.copy();new[3]&=~(termios.ICANON|termios.ECHO);start=time.monotonic();out=sys.stdout
 try:
  termios.tcsetattr(fd,termios.TCSANOW,new);out.write('\033[?25l');frame=0
  while True:
   t=(time.monotonic()-start)*speed;rows=[]
   for y in range(height):
    line=[];v=(y+.5)/height
    for x in range(width):
     u=(x-width/2)/height;seed,phase,length=drops[x];trail=(int(t*10+phase*(height+6))-y)%(height+6)
     if abs(u)<v*1.35 and not ((u/.27)**2+((v-.91)/.29)**2<1 or (-.8<u<-.25 and abs(v-(.28-u*.46))<.04)):
      rgb=tuple(round(c*255) for c in colorsys.hsv_to_rgb((t*.22+x/width*.8+v*.3)%1,.53,1)) if d['Farbe']=='Regenbogen' else ((244,206,146) if d['Farbe']=='Gold' else (159,221,255));line.append('\033[38;2;%d;%d;%dm█'%rgb)
     elif seed<density and trail<length:line.append(('\033[38;5;222m' if trail==0 else '\033[38;5;137m')+'٠١٢٣٤٥٦٧٨٩'[(x+y+int(t*9))%10])
     else:line.append(' ')
    rows.append(' '*left+''.join(line)+'\033[0m')
   out.write(('\033[%dA'%height if frame else '')+'\r'+'\r\n'.join(rows)+'\r\n');out.flush();frame+=1
   if d['Modus']=='Standbild' or time.monotonic()-start>=duration or select.select([fd],[],[],.09)[0]:break
 finally:
  termios.tcsetattr(fd,termios.TCSANOW,old);out.write('\033[0m\033[?25h');out.flush()
if __name__=='__main__':menu() if '--settings' in sys.argv else run()
