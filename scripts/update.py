"""Append-only public daily agenda; optional editorial RSS discovery; stdlib only."""
import argparse,calendar,datetime as dt,hashlib,json,random,re,time,unicodedata,urllib.request,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo
from enrichment import curated, enrich as rich_enrich
from classics import expand
from nextgen import listening_note, plain
PROFILE_CACHE={}
ROOT=Path(__file__).resolve().parents[1]/'site/data'
FEED='https://pitchfork.com/feed/reviews/best/albums/rss'
UA='needle-daily/0.1 (public music discovery; GitHub Actions)'
def read(name,default):
 p=ROOT/name;return json.loads(p.read_text()) if p.exists() else default
def write(name,value):
 p=ROOT/name;tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');tmp.replace(p)
def fetch(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA,'Accept':'application/json, application/xml, text/xml, */*'}),timeout=15) as r:return r.read()
def mb(path,params):
 time.sleep(1.15);return json.loads(fetch('https://musicbrainz.org/ws/2/'+path+'?'+urllib.parse.urlencode(dict(params,fmt='json'))))
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalnum())
def key(a):return norm(a['artist'])+'|'+norm(a['title'])
def cutoff(day):
 m=day.month-6;y=day.year
 if m<=0:m+=12;y-=1
 return dt.date(y,m,min(day.day,calendar.monthrange(y,m)[1]))
def eligible(a,day,kind):
 if a['kind']!=kind:return False
 if kind=='classic':return int(a['date'][:4])<day.year
 try:return cutoff(day)<=dt.date.fromisoformat(a['date'])<=day
 except ValueError:return False
def group(artist,title):
 q='releasegroup:"'+title.replace('"','')+'" AND artist:"'+artist.replace('"','')+'"'
 for g in mb('release-group',{'query':q,'limit':8}).get('release-groups',[]):
  credited=''.join(x.get('name',x.get('artist',{}).get('name',''))+x.get('joinphrase','') for x in g.get('artist-credit',[]))
  if norm(g['title'])==norm(title) and norm(credited)==norm(artist) and g.get('primary-type')=='Album' and set(g.get('secondary-types',[]))<= {'Live'}:return g
 return None
def enrich(a,g):
 # Cheap discovery first; deeper work is scheduled in a bounded queue.
 a['mbid']=g['id'];a.setdefault('type','Ao vivo' if 'Live' in g.get('secondary-types',[]) else 'Estúdio')
 a['cover']=a.get('cover') or f"https://coverartarchive.org/release-group/{g['id']}/front-500"
 a['metadata_source']=f"https://musicbrainz.org/release-group/{g['id']}"
def discover(catalog,day):
 try:root=ET.fromstring(fetch(FEED))
 except Exception as e:print('RSS unavailable; preserving catalogue:',e);return
 known={key(a) for a in catalog};seen={a.get('mbid') for a in catalog if a.get('mbid')}
 for item in root.findall('.//item')[:25]:
  title=(item.findtext('title') or '').strip();url=(item.findtext('link') or '').strip()
  if not url.startswith('https://pitchfork.com/reviews/albums/') or ': ' not in title:continue
  artist,name=title.split(': ',1);name=re.sub(r'\s+Album Review$','',name).strip()
  if not artist or not name or norm(artist)+'|'+norm(name) in known:continue
  try:
   g=group(artist,name)
   if not g or g['id'] in seen:continue
   date=g.get('first-release-date','');a=dict(id=g['id'],artist=artist,title=name,date=date,kind='recent',genre='',source='Pitchfork · Best New Albums (RSS)',source_url=url,comment='Selecionado pela distinção editorial Best New Albums. Ouve o disco do início ao fim e repara na relação entre os arranjos e a sequência das faixas. Ainda sem comentário editorial individual.',comment_auto=True)
   if not eligible(a,day,'recent'):continue
   excerpt=' '.join(plain(item.findtext('description') or '').split()[:25])
   if excerpt:a['review_excerpt']=excerpt
   enrich(a,g);catalog.append(a);known.add(key(a));seen.add(g['id']);print('Added',artist,name)
  except Exception as e:print('Skipped candidate:',title,e)
def discover_classics(catalog,agenda,day):
 expand(catalog,day,mb,read,write,key,norm)
def schedule(catalog,agenda,day,horizon=2):
 # A shuffled block of ten calendar days (7 recent, 3 classic), not a mutable browser draw.
 used={x['id'] for x in agenda.values()};start=dt.date(2026,11,30)
 for delta in range(horizon+1):
  d=day+dt.timedelta(days=delta);s=d.isoformat()
  if s in agenda:continue
  block,index=divmod((d-start).days,10);slots=['recent']*7+['classic']*3
  random.Random('needle-slot-v1:'+str(block)).shuffle(slots);kind=slots[index]
  pool=[a for a in catalog if a['id'] not in used and eligible(a,d,kind)]
  if not pool: print('No unused',kind,'for',s);continue
  pool.sort(key=lambda a:a['id']);pick=random.Random('needle-album-v1:'+s).choice(pool)
  agenda[s]={'id':pick['id'],'kind':kind};used.add(pick['id'])
 return dict(sorted(agenda.items()))
def main():
 p=argparse.ArgumentParser();p.add_argument('--offline',action='store_true');p.add_argument('--day');args=p.parse_args();day=dt.date.fromisoformat(args.day) if args.day else dt.datetime.now(ZoneInfo('Europe/Lisbon')).date()
 catalog=read('catalog.json',[]);agenda=read('agenda.json',{})
 curated(catalog)
 if not args.offline:
  discover(catalog,day)
  discover_classics(catalog,agenda,day)
 agenda=schedule(catalog,agenda,day)
 if not args.offline:
  # Prioritize the revealed/scheduled albums, then progressively fill the rest.
  priority={v['id']:d for d,v in sorted(agenda.items(),reverse=True)}
  def order(a):
   d=priority.get(a['id']); age=abs((dt.date.fromisoformat(d)-day).days) if d else 99999
   return (0 if age<=3 else 1, 0 if not a.get('profile_v3') else 1, a.get('metadata_checked',''),age,a['id'])
  queue=[a for a in catalog if not a.get('metadata_checked') or not a.get('spotify_v3_checked') or (not a.get('profile_v3') and a['metadata_checked']<day.isoformat()) or (not a.get('spotify') and a['metadata_checked']<= (day-dt.timedelta(days=7)).isoformat()) or a['metadata_checked']<= (day-dt.timedelta(days=30)).isoformat()]
  for a in sorted(queue,key=order)[:6]:
   try:
    g=mb('release-group/'+a['mbid'],{'inc':'artist-credits+genres+url-rels'}) if a.get('mbid') else group(a['artist'],a['title'])
    if g:
     if not a.get('mbid'):g=mb('release-group/'+g['id'],{'inc':'artist-credits+genres+url-rels'})
     rich_enrich(a,g,mb,fetch,PROFILE_CACHE)
    listening_note(a)
    a['metadata_checked']=day.isoformat();a['spotify_checked']=day.isoformat();a['spotify_v3_checked']=day.isoformat()
   except Exception as e:print('Enrichment retry next run:',a['id'],e)
 for a in catalog:
  if a.get('comment_mode')=='Nota editorial assistida por IA':
   a['comment_auto']=True;a.pop('comment_source',None);listening_note(a)
  elif a.get('comment_auto') and not a.get('comment_mode'):listening_note(a)
 curated(catalog)
 write('catalog.json',catalog);write('agenda.json',agenda)
if __name__=='__main__':main()
