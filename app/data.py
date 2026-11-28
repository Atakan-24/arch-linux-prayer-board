import functools, json, math, os, re, subprocess, sys, tempfile
from datetime import date,datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
ZONE=ZoneInfo('Africa/Cairo')
SOURCE='https://fazilettakvimi.com/en/namaz-vakitleri/egypt/cairo/'
CACHE=Path.home()/'.cache/arch-prayer-board/zeiten.json'
NAMES={'Imsak':'Imsak','Fajr':'Fajr','Sunrise':'Sonnenaufgang','Zuhr':'Dhuhr','Asr':'Asr','Maghrib':'Maghrib','Ishâ':'Ischa'}
INFO={'Imsak':'Ende der Ischa-Zeit · Imsak','Sunrise':'Fajr endet mit Sonnenaufgang','Zuhr':'Dhuhr beginnt','Asr':'Dhuhr endet · Asr beginnt','Maghrib':'Asr endet · Maghrib beginnt','Ishâ':'Maghrib endet · Ischa beginnt'}

def check_day(day,vals):
    if set(vals)!=set(NAMES): raise ValueError('Unvollständiger Tagesplan')
    ts=[datetime.fromisoformat(vals[k]) for k in NAMES]
    if any(t.tzinfo is None or t.astimezone(ZONE).date().isoformat()!=day for t in ts) or any(x.timestamp()>=y.timestamp() for x,y in zip(ts,ts[1:])): raise ValueError('Unplausibler Tag')

def parse(body):
    if not re.search(r'<title>\s*'+re.escape(CITY)+r' Prayer Times\s*[–-][^<>]+\|\s*Fazilet Calendar\s*</title>',body,re.I): raise ValueError('Stadt oder Quelle falsch')
    days={}
    for m in re.finditer(r'<tr\b[^>]*>\s*<th\b[^>]*scope="row"[^>]*>([^<]+)</th>(.*?)</tr>',body,re.S|re.I):
        key=m[1].strip();
        if key not in NAMES:continue
        for raw,wall in re.findall(r'<time\b[^>]*datetime="([^"]+)"[^>]*>(\d\d:\d\d)</time>',m[2],re.I):
            dt=datetime.fromisoformat(raw.replace('Z','+00:00')); local=dt.astimezone(ZONE); day=local.date().isoformat()
            if dt.tzinfo is None or local.strftime('%H:%M')!=wall:raise ValueError('Uhrzeit passt nicht zu Kairo')
            rec=days.setdefault(day,{}); value=dt.isoformat()
            if key in rec and rec[key]!=value:raise ValueError('Widersprüchliche Zeit')
            rec[key]=value
    if len(days)<2:raise ValueError('Kein mehrtägiger Fazilet-Plan gefunden')
    for d,v in days.items():check_day(d,v)
    return days

def parse_hijri(body,days):
    # The dated three-day records belong to the same Cairo page as the timetable.
    from html import unescape
    plain=re.sub(r'\\+(?=")','',unescape(body)); result={}
    for day,title in re.findall(r'"date"\s*:\s*"(\d{4}-\d\d-\d\d)"\s*,\s*"hijri"\s*:\s*"([^"\\<>]{5,70})"',plain):
        if day not in days or not re.fullmatch(r'(?:[1-9]|[12][0-9]|30) [^\W\d_][\w\s’\'\-âîé]+ \d{4}',title):continue
        if day in result and result[day]!=title:return {}
        result[day]=title
    return result

def hijri_for(days,dates,now):
    now=now.astimezone(ZONE); day=now.date(); key=day.isoformat()
    if key not in days: return ''
    if now.timestamp() >= datetime.fromisoformat(days[key]['Maghrib']).timestamp(): key=(day+timedelta(days=1)).isoformat()
    val=dates.get(key,'');return val if isinstance(val,str) and len(val)<=70 else ''

def refresh():
    body=subprocess.check_output(['/usr/bin/curl','--proto','=https','--fail','--silent','--show-error','--location','--max-time','24','--max-filesize','2000000',SOURCE],timeout=26).decode(); days=parse(body);today=datetime.now(ZONE).date();
    if today.isoformat() not in days:raise ValueError('Kein aktueller Kairo-Tag; vorhandener Cache bleibt bestehen')
    CACHE.parent.mkdir(mode=0o700,exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=CACHE.parent,delete=False) as f:json.dump({'source':SOURCE,'days':days,'hijri':parse_hijri(body,days)},f,ensure_ascii=False)
    os.replace(f.name,CACHE);return days

@functools.lru_cache(maxsize=2)
def cached(stamp):
    obj=json.loads(CACHE.read_text()); assert obj['source']==SOURCE
    for day,vals in obj['days'].items():check_day(day,vals)
    return obj['days'],obj.get('hijri',{})

def from_days(days,now):
    now=now.astimezone(ZONE); day=now.date().isoformat(); out={'date':day,'clock':now.strftime('%H:%M:%S'),'rows':[],'next_label':'','next_time':'','next_date':'','remaining':None,'phase':'normal','available':False,'hinweis':'Keine bestätigten Fazilet-Zeiten verfügbar.'}
    if day not in days:return out
    vals=days[day];out.update(available=True,rows=[(name,datetime.fromisoformat(vals[k]).astimezone(ZONE).strftime('%H:%M')) for k,name in NAMES.items()],hinweis='Kein bestätigter nächster Termin.')
    for d in [day,(now.date()+timedelta(days=1)).isoformat()]:
        for k in NAMES:
            if d not in days:continue
            dt=datetime.fromisoformat(days[d][k]).astimezone(ZONE);delta=math.ceil(dt.timestamp()-now.timestamp())
            if delta<=0:continue
            out.update(next_label=NAMES[k],next_time=dt.strftime('%H:%M'),next_date=d,remaining=delta,phase='pulse' if delta<=300 else 'warn' if delta<=1800 else 'normal',hinweis=INFO.get(k,'Fajr · nächster Zeitpunkt'));return out
    return out

def edited_day(day,base,changes):
    result=dict(base)
    for key,value in changes.items():
        if key not in NAMES or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',value):raise ValueError('Use HH:MM (00:00–23:59).')
        result[key]=datetime.fromisoformat(day+'T'+value).replace(tzinfo=ZONE).isoformat()
    try:check_day(day,result)
    except ValueError:raise ValueError('Times must stay in chronological order.')
    return result

EDITFILE=Path.home()/'.config/arch-prayer-board/local-times.json'
def with_edits(days):
    try:
        changes=json.loads(EDITFILE.read_text());return {day:edited_day(day,base,changes[day]) if day in changes else base for day,base in days.items()}
    except (OSError,ValueError,TypeError,AttributeError):return days


DEFAULT_SOURCE=SOURCE
DEFAULT_CACHE=CACHE
DEFAULT_EDIT=EDITFILE
CITYFILE=Path.home()/'.config/arch-prayer-board/location.json'
CITY='Cairo'
def location_paths(url):
    import hashlib
    if not re.fullmatch(r'https://fazilettakvimi\.com/en/namaz-vakitleri/[a-z0-9-]+/[a-z0-9-]+/',url):raise ValueError('Paste an English Fazilet city timetable link.')
    tag=hashlib.sha256(url.encode()).hexdigest()[:20]
    return (DEFAULT_CACHE,DEFAULT_EDIT) if url==DEFAULT_SOURCE else (DEFAULT_CACHE.with_name('city-'+tag+'.json'),DEFAULT_EDIT.with_name('times-'+tag+'.json'))
def activate_city(url,name,zone):
    global SOURCE,CITY,ZONE,CACHE,EDITFILE
    paths=location_paths(url);tz=ZoneInfo(zone);CACHE,EDITFILE=paths;SOURCE,CITY,ZONE=url,name,tz;cached.cache_clear()
def sync_city():
    if CITYFILE.exists():
        url,name,zone=json.loads(CITYFILE.read_text());
        if url!=SOURCE:activate_city(url,name,zone)
def choose_city(url,commit=True):
    from html import unescape
    url=url.strip().rstrip('/')+'/';location_paths(url);body=subprocess.check_output(['/usr/bin/curl','--proto','=https','--fail','--silent','--show-error','--max-time','18','--max-filesize','2000000',url],timeout=20).decode();title=re.search(r'<title>([^<>]+?) Prayer Times\s*[–-]\s*[^<>]+?\|\s*Fazilet Calendar</title>',body,re.I);z=re.search(r'"timeZone"\s*:\s*"([A-Za-z0-9_+/.-]+)"\s*,\s*"days"',body.replace(chr(92),''));
    if not title or not z:raise ValueError('City or timezone missing from the official timetable.')
    name=unescape(title[1]).strip();zone=z[1];activate_city(url,name,zone);days=parse(body);today=datetime.now(ZONE).date();
    if not all((today+timedelta(days=i)).isoformat() in days for i in (0,1)):raise ValueError('No current timetable for today and tomorrow.')
    if commit:
        for path,obj in [(CACHE,{'source':url,'days':days,'hijri':parse_hijri(body,days)}),(CITYFILE,[url,name,zone])]:
            path.parent.mkdir(exist_ok=True,parents=True)
            with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:json.dump(obj,f)
            os.replace(f.name,path)
    return name,zone
sync_city()

def snapshot(now=None):
    sync_city()
    try: days,dates=cached(CACHE.stat().st_mtime_ns)
    except (OSError,KeyError,ValueError,TypeError,AssertionError):days,dates={},{}
    now=now or datetime.now(ZONE);out=from_days(with_edits(days),now);out['hijri']=hijri_for(days,dates,now);return out

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='location':print(*choose_city(sys.argv[2]))
    elif sys.argv[1:]==['refresh']:print('Fazilet/Kairo:',*sorted(refresh()))
    elif sys.argv[1:]==['status']:print(json.dumps(snapshot(),ensure_ascii=False))
    else:sys.exit(2)
