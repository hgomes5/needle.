"""Append-only public daily agenda; optional editorial RSS discovery; stdlib only."""
import argparse,calendar,datetime as dt,hashlib,json,random,re,time,unicodedata,urllib.request,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo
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
 a['mbid']=g['id'];a.setdefault('type','Ao vivo' if 'Live' in g.get('secondary-types',[]) else 'Estúdio')
 a['cover']=a.get('cover') or f"https://coverartarchive.org/release-group/{g['id']}/front-500"
 a['metadata_source']=f"https://musicbrainz.org/release-group/{g['id']}"
 try:
  releases=mb('release',{'release-group':g['id'],'inc':'labels+url-rels','limit':25}).get('releases',[])
  official=sorted((r for r in releases if r.get('status')=='Official'),key=lambda r:r.get('date') or '9999')
  if official:
   r=official[0]; a['label']=a.get('label') or ', '.join(dict.fromkeys(x['label']['name'] for x in r.get('label-info',[]) if x.get('label') and x['label']['name']!='[no label]'))
   details=mb('release/'+r['id'],{'inc':'artist-rels+place-rels+url-rels'})
   for field,entity,types in [('producers','artist',{'producer'}),('studio','place',{'recorded at'}),('engineer','artist',{'engineer','recording engineer'}),('mastering','artist',{'mastering'})]:
    found=[x[entity]['name'] for x in details.get('relations',[]) if x.get('type') in types and entity in x]
    if found and not a.get(field):a[field]=', '.join(dict.fromkeys(found));a['credit_source']='https://musicbrainz.org/release/'+r['id']
   for release in official:
    for rel in release.get('relations',[]):
     url=rel.get('url',{}).get('resource','')
     if re.match(r'https://(?:www\.|listen\.)?tidal\.com/(?:browse/)?album/\d+',url):a['tidal']=url;return
 except Exception as e:print('Optional credits unavailable:',e)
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
   enrich(a,g);catalog.append(a);known.add(key(a));seen.add(g['id']);print('Added',artist,name)
  except Exception as e:print('Skipped candidate:',title,e)
def discover_classics(catalog,agenda,day):
 # MusicBrainz's openly licensed metadata for a published critical list.
 series='bb3d9d84-75b8-4e67-8ad7-dcc38f764bf3'
 used={x['id'] for x in agenda.values()}
 if sum(a['kind']=='classic' and a['id'] not in used for a in catalog)>=35:return
 try:rels=mb('series/'+series,{'inc':'release-group-rels'}).get('relations',[])
 except Exception as e:print('Classic series unavailable:',e);return
 known={key(a) for a in catalog};seen={a.get('mbid') for a in catalog if a.get('mbid')}
 groups=[x['release-group'] for x in rels if 'release-group' in x];random.Random('needle-classics-v1').shuffle(groups)
 added=0
 for stub in groups[:200]:
  if added>=20:break
  if stub['id'] in seen:continue
  try:
   g=mb('release-group/'+stub['id'],{'inc':'artist-credits+genres'});types=set(g.get('secondary-types',[]))
   if g.get('primary-type')!='Album' or not types<={'Live'}:continue
   artist=''.join(x.get('name',x.get('artist',{}).get('name',''))+x.get('joinphrase','') for x in g.get('artist-credit',[]));title=g['title'];date=g.get('first-release-date','')
   if not artist or not date or int(date[:4])>=day.year or norm(artist)+'|'+norm(title) in known:continue
   a=dict(id=g['id'],mbid=g['id'],artist=artist,title=title,date=date,kind='classic',type='Ao vivo' if 'Live' in types else 'Estúdio',genre=', '.join(x['name'] for x in sorted(g.get('genres',[]),key=lambda x:-x.get('count',0))[:2]),cover=f"https://coverartarchive.org/release-group/{g['id']}/front-500",source='Rolling Stone · 500 Greatest Albums (2023)',source_url='https://musicbrainz.org/series/'+series,comment='Incluído numa seleção histórica de referência. Vale a pena ouvir o álbum completo, prestando atenção à sequência e à identidade sonora. Ainda sem comentário editorial individual.',comment_auto=True)
   catalog.append(a);seen.add(g['id']);known.add(key(a));added+=1
  except Exception as e:print('Classic candidate skipped:',e)
 print('New classics:',added)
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
 if not args.offline:
  discover(catalog,day)
  discover_classics(catalog,agenda,day)
  for a in catalog:
   if not a.get('mbid'):
    try:
     g=group(a['artist'],a['title'])
     if g:enrich(a,g)
    except Exception as e:print('Metadata unavailable:',a['id'],e)
 agenda=schedule(catalog,agenda,day)
 if not args.offline:
  upcoming={v['id'] for d,v in agenda.items() if d>=day.isoformat()}
  for a in catalog:
   if a['id'] in upcoming and a.get('mbid') and not a.get('enriched'):
    try:
     g=mb('release-group/'+a['mbid'],{});enrich(a,g);a['enriched']=True
    except Exception as e:print('Upcoming metadata unavailable:',e)
 write('catalog.json',catalog);write('agenda.json',agenda)
if __name__=='__main__':main()
