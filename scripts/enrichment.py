"""Conservative metadata enrichment. No private streaming endpoints or inferred master resolution."""
import json,re,datetime as dt,urllib.parse
from pathlib import Path
from collections import defaultdict
from nextgen import portrait, album_context, listening_note
SEED=Path(__file__).with_name('verified.json')
FIELDS={'producer':'producers','co-producer':'producers','recorded at':'studio','recording engineer':'engineer','engineer':'engineer','mix':'mixing','mixing':'mixing','mastering':'mastering'}
def fill(a,k,v):
 if v and not a.get(k):a[k]=v

def curated(catalog):
 rows=json.loads(SEED.read_text())
 for a in catalog:
  for x in rows:
   if a['id']==x['id'] or (a['artist'].casefold()==x['artist'].casefold() and a['title'].casefold()==x['title'].casefold()):
    audio={'bits','khz','edition','format','audio_source'}
    has_audio=any(a.get(k) for k in ('bits','khz','audio_source'))
    for k,v in x.items():
     if k in ('credit_links','audio_links'):
      for item in v:add_link(a,k,item['label'],item['url'])
     elif k not in ('id','title','artist') and not (has_audio and k in audio):fill(a,k,v)

def links(a,rels):
 for rel in rels:
  url=rel.get('url',{}).get('resource',''); u=urllib.parse.urlparse(url);host=u.hostname or ''
  if u.scheme!='https':continue
  if host in ('tidal.com','www.tidal.com','listen.tidal.com') and re.match(r'^/(?:browse/)?album/\d+/?$',u.path):fill(a,'tidal',url)
  elif host=='open.spotify.com' and not u.port and not u.username and not u.password:
   m=re.fullmatch(r'/(?:intl-[a-z]{2}(?:-[a-z]{2})?/)?album/([A-Za-z0-9]{22})/?',u.path,re.I)
   if m:fill(a,'spotify','https://open.spotify.com/album/'+m[1])
  elif host in ('discogs.com','www.discogs.com') and re.match(r'^/(?:release|master)/',u.path):add_link(a,'credit_links','Discogs · edição / créditos',url)
  elif host=='bandcamp.com' or host.endswith('.bandcamp.com'):
   if u.path.startswith('/album/'):add_link(a,'credit_links','Bandcamp · edição / créditos',url)
  elif host in ('qobuz.com','www.qobuz.com','play.qobuz.com','open.qobuz.com'):
   if '/album/' in u.path:add_link(a,'audio_links','Qobuz · consultar edição',url)

def add_link(a,key,label,url):
 entries=a.setdefault(key,[])
 if not any(x['url']==url for x in entries) and len(entries)<6:entries.append(dict(label=label,url=url))

def relations(details):
 yield from details.get('relations',[])
 for medium in details.get('media',[]):
  for track in medium.get('tracks',[]):yield from track.get('recording',{}).get('relations',[])

def credit_fields(details):
 out=defaultdict(list)
 for rel in relations(details):
  k=FIELDS.get(rel.get('type'));entity=rel.get('place') if k=='studio' else rel.get('artist')
  if k and entity and entity.get('name') and entity['name'] not in out[k]:out[k].append(entity['name'])
 return {k:', '.join(v) for k,v in out.items()}

def artist_profile(stub,mb,fetch):
 aid=stub['id'];d=mb('artist/'+aid,{'inc':'url-rels+genres'});life=d.get('life-span') or {}
 p={'name':d.get('name') or stub.get('name'),'source':'https://musicbrainz.org/artist/'+aid,'area':(d.get('begin-area') or d.get('area') or {}).get('name'),'type':{'Person':'Artista individual','Group':'Grupo','Orchestra':'Orquestra','Choir':'Coro'}.get(d.get('type'),d.get('type')),'begin':life.get('begin'),'end':life.get('end'),'genres':', '.join(x['name'] for x in sorted(d.get('genres',[]),key=lambda x:-x.get('count',0))[:4])}
 for r in d.get('relations',[]):
  url=r.get('url',{}).get('resource','');u=urllib.parse.urlparse(url)
  if u.scheme!='https':continue
  if r.get('type')=='official homepage':p.setdefault('website',url)
  if u.hostname=='www.wikidata.org' and re.fullmatch(r'/wiki/Q\d+',u.path):p['wikidata']=url
  if u.hostname in ('pt.wikipedia.org','en.wikipedia.org') and u.path.startswith('/wiki/'):p.setdefault('wiki',url)
 try:
  if p.get('wikidata'):
   q=p['wikidata'].rsplit('/',1)[1];wd=json.loads(fetch('https://www.wikidata.org/wiki/Special:EntityData/'+q+'.json'))['entities'][q]
   try:
    photo=portrait(wd,fetch)
    if photo:p['photo']=photo
   except Exception as e:print('Optional artist photo unavailable:',e)
   desc=wd.get('descriptions',{});p['bio']=(desc.get('pt') or desc.get('en') or {}).get('value');p['bio_source']=p['wikidata']
   for lang in ('ptwiki','enwiki'):
    if lang in wd.get('sitelinks',{}):p['wiki']=wd['sitelinks'][lang]['url'];break
  if p.get('wiki'):
   u=urllib.parse.urlparse(p['wiki']);host=u.hostname
   if host in ('pt.wikipedia.org','en.wikipedia.org'):
    params={'action':'query','prop':'extracts','exintro':1,'explaintext':1,'exsentences':3,'format':'json','formatversion':2,'redirects':1,'titles':urllib.parse.unquote(u.path[6:]).replace('_',' ')}
    pages=json.loads(fetch('https://'+host+'/w/api.php?'+urllib.parse.urlencode(params)))['query']['pages'];text=pages[0].get('extract','').strip()
    if text:
     p['bio']=text[:1200];p['bio_source']=p['wiki'];p['bio_license']='Excerto da Wikipédia ('+host.split('.')[0]+'), CC BY-SA 4.0; consultar artigo e histórico de autores.'
 except Exception as e:print('Optional artist biography unavailable:',e)
 if not p.get('bio'):
  p['bio']=' · '.join(str(v) for v in (p.get('type'),p.get('area'),p.get('genres')) if v) or 'Descrição biográfica ainda não disponível.'
  p['bio_source']=p['source']
 return p

def enrich(a,g,mb,fetch,profiles):
 a['mbid']=g['id'];fill(a,'type','Ao vivo' if 'Live' in g.get('secondary-types',[]) else 'Estúdio');cover=f"https://coverartarchive.org/release-group/{g['id']}/front-500";fill(a,'cover',cover)
 if a['cover']!=cover:fill(a,'cover_alt',cover)
 a['metadata_source']=f"https://musicbrainz.org/release-group/{g['id']}"
 fill(a,'genre',', '.join(x['name'] for x in sorted(g.get('genres',[]),key=lambda x:-x.get('count',0))[:3]));links(a,g.get('relations',[]))
 if not a.get('artist_profiles') or not a.get('profile_v2'):
  ps=[]
  for c in g.get('artist-credit',[])[:4]:
   stub=c.get('artist',{});aid=stub.get('id')
   if not aid:continue
   try:
    if aid not in profiles:profiles[aid]=artist_profile(stub,mb,fetch)
    ps.append(profiles[aid])
   except Exception as e:print('Artist unavailable:',e)
  if ps:
   a['artist_profiles']=ps;a['profile_v2']=True
 if not a.get('album_context') and fetch:
  try:album_context(a,g,fetch)
  except Exception as e:print('Optional album context unavailable:',e)
 releases=mb('release',{'release-group':g['id'],'inc':'labels+url-rels+media','limit':100}).get('releases',[])
 official=sorted((r for r in releases if r.get('status')=='Official'),key=lambda r:(r.get('date') or '9999',r['id']))
 if not official:return
 formats=[]
 for r in official:
  links(a,r.get('relations',[]))
  for m in r.get('media',[]):
   f=m.get('format')
   if f and f not in formats:formats.append(f)
   if f=='CD':fill(a,'cd_source','https://musicbrainz.org/release/'+r['id'])
 fill(a,'release_formats',', '.join(formats[:8]));first=official[0];fill(a,'label',', '.join(dict.fromkeys(x['label']['name'] for x in first.get('label-info',[]) if x.get('label') and x['label']['name']!='[no label]')))
 # Only add credits from editions from the original release year, never a later remaster.
 year=a['date'][:4]; candidates=[r for r in official if (r.get('date') or '')[:4]==year];candidates=candidates[:3] or [first]
 for r in candidates:
  try:
   detail=mb('release/'+r['id'],{'inc':'artist-rels+place-rels+url-rels+recordings+recording-level-rels+labels'});url='https://musicbrainz.org/release/'+r['id'];links(a,detail.get('relations',[]))
   tracks=[t for m in detail.get('media',[]) for t in m.get('tracks',[])];lengths=[t.get('length') or t.get('recording',{}).get('length') for t in tracks]
   if r==first or r in candidates:
    if tracks:
     fill(a,'track_count',len(tracks));fill(a,'sample_tracks',[t.get('title') or t.get('recording',{}).get('title') for t in (tracks[0],tracks[-1]) if t.get('title') or t.get('recording',{}).get('title')])
    if lengths and all(lengths):
     seconds=round(sum(lengths)/1000);fill(a,'duration',f'{seconds//60} min {seconds%60:02d} s')
   if (r.get('date') or '')[:4]!=year:continue
   fields=credit_fields(detail);added=False
   for k,v in fields.items():
    if v and not a.get(k):a[k]=v;added=True
   if added:add_link(a,'credit_links','MusicBrainz · créditos da edição / faixas',url)
  except Exception as e:print('Edition details unavailable:',e)

