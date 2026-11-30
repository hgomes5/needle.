"""Conservative metadata enrichment. No private streaming endpoints or inferred master resolution."""
import json,re,datetime as dt,urllib.parse
from pathlib import Path
from collections import defaultdict
from nextgen import portrait, album_context, listening_note, api, wikidata, wiki_extract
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
  if host=='music.youtube.com' and (re.fullmatch(r'/browse/MPRE[A-Za-z0-9_-]+',u.path) or (u.path=='/playlist' and re.fullmatch(r'OLAK5uy_[A-Za-z0-9_-]+',urllib.parse.parse_qs(u.query).get('list',[''])[0]))):fill(a,'youtube_music',url)
  elif host in ('tidal.com','www.tidal.com','listen.tidal.com') and re.match(r'^/(?:browse/)?album/\d+/?$',u.path):fill(a,'tidal',url)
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

def claim_values(entity,prop):
 return [x.get('mainsnak',{}).get('datavalue',{}).get('value') for x in entity.get('claims',{}).get(prop,[]) if x.get('rank')!='deprecated']

def social(p,url):
 u=urllib.parse.urlparse(url);host=(u.hostname or '').removeprefix('www.');path=u.path.strip('/')
 if u.scheme!='https' or u.username or u.password:return
 if host=='instagram.com' and re.fullmatch(r'[A-Za-z0-9_.]{1,30}',path) and path not in ('p','reel','explore','accounts'):fill(p,'instagram','https://www.instagram.com/'+path+'/')
 elif host=='facebook.com' and path:fill(p,'facebook',url)
 elif host=='youtube.com' and (path.startswith('@') or path.startswith('channel/')):fill(p,'youtube',url)

def artist_profile(stub,mb,fetch):
 aid=stub['id'];d=mb('artist/'+aid,{'inc':'url-rels+genres'});life=d.get('life-span') or {}
 p={'name':d.get('name') or stub.get('name'),'source':'https://musicbrainz.org/artist/'+aid,'area':(d.get('begin-area') or d.get('area') or {}).get('name'),'type':{'Person':'Artista individual','Group':'Grupo','Orchestra':'Orquestra','Choir':'Coro'}.get(d.get('type'),d.get('type')),'begin':life.get('begin'),'end':life.get('end'),'genres':', '.join(x['name'] for x in sorted(d.get('genres',[]),key=lambda x:-x.get('count',0))[:4])}
 for r in d.get('relations',[]):
  url=r.get('url',{}).get('resource','');u=urllib.parse.urlparse(url)
  if u.scheme!='https':continue
  if r.get('type')=='official homepage':p.setdefault('website',url)
  if r.get('type') in ('social network','official homepage','youtube'):social(p,url)
  if u.hostname=='www.wikidata.org' and re.fullmatch(r'/wiki/Q\d+',u.path):p['wikidata']=url
  if u.hostname in ('pt.wikipedia.org','en.wikipedia.org') and u.path.startswith('/wiki/'):p.setdefault('wiki',url)
 wd={};wiki_urls=[];wiki_photo=None
 if p.get('wiki'):wiki_urls.append(p['wiki'])
 # Recover the item ID and a free article image from an exact, linked Wikipedia page.
 for url in list(wiki_urls):
  try:
   u=urllib.parse.urlparse(url);page=api(fetch,'https://'+u.hostname+'/w/api.php',{'action':'query','prop':'pageprops|pageimages','piprop':'name','pilicense':'free','format':'json','formatversion':2,'redirects':1,'titles':urllib.parse.unquote(u.path[6:])})['query']['pages'][0]
   q=page.get('pageprops',{}).get('wikibase_item','');wiki_photo=page.get('pageimage')
   if re.fullmatch(r'Q\d+',q):fill(p,'wikidata','https://www.wikidata.org/wiki/'+q)
  except Exception as e:print('Optional artist page metadata:',e)
 if not p.get('wikidata') and re.fullmatch(r'[0-9a-f-]{36}',aid):
  try:
   query='SELECT ?item WHERE { ?item wdt:P434 '+json.dumps(aid)+' . } LIMIT 2';res=api(fetch,'https://query.wikidata.org/sparql',{'query':query,'format':'json'}).get('results',{}).get('bindings',[]);ids=[r.get('item',{}).get('value','').rsplit('/',1)[-1] for r in res]
   if len(ids)==1 and re.fullmatch(r'Q\d+',ids[0]):p['wikidata']='https://www.wikidata.org/wiki/'+ids[0]
  except Exception as e:print('Optional artist ID lookup:',e)
 if p.get('wikidata'):
  try:
   wd=wikidata(fetch,p['wikidata'].rsplit('/',1)[1]);desc=wd.get('descriptions',{});p['bio']=(desc.get('pt') or desc.get('en') or {}).get('value');p['bio_source']=p['wikidata']
   for lang in ('ptwiki','enwiki'):
    url=wd.get('sitelinks',{}).get(lang,{}).get('url')
    if url:wiki_urls.append(url)
   for prop,base in [('P2003','https://www.instagram.com/'),('P2013','https://www.facebook.com/'),('P2397','https://www.youtube.com/channel/')]:
    for value in claim_values(wd,prop):
     if isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_.-]+',value):social(p,base+value)
   for url in claim_values(wd,'P856'):
    if isinstance(url,str) and url.startswith('https://'):fill(p,'website',url)
  except Exception as e:print('Optional Wikidata artist metadata:',e)
 for url in sorted(set(wiki_urls),key=lambda u:('pt.wikipedia.org' not in u,u)):
  try:
   text=wiki_extract(fetch,url,4)
   if len(text)>len(p.get('bio') or '') and (len(p.get('bio') or '')<220 or 'pt.wikipedia.org' in url):
    p['bio']=text;p['wiki']=url;p['bio_source']=url;p['bio_license']='Excerto da Wikipédia, CC BY-SA 4.0; consultar artigo e histórico de autores.'
   if not wiki_photo:
    u=urllib.parse.urlparse(url);page=api(fetch,'https://'+u.hostname+'/w/api.php',{'action':'query','prop':'pageimages','piprop':'name','pilicense':'free','format':'json','formatversion':2,'redirects':1,'titles':urllib.parse.unquote(u.path[6:])})['query']['pages'][0];wiki_photo=page.get('pageimage')
  except Exception as e:print('Optional artist biography unavailable:',e)
 try:
  photo=portrait(wd,fetch)
  if not photo and wiki_photo:photo=portrait({'claims':{'P18':[{'mainsnak':{'datavalue':{'value':wiki_photo}}}]}},fetch)
  if photo:p['photo']=photo
 except Exception as e:print('Optional artist photo unavailable:',e)
 if not p.get('bio'):
  p['bio']=' · '.join(str(v) for v in (p.get('type'),p.get('area'),p.get('genres')) if v) or 'Descrição biográfica ainda não disponível.'
  p['bio_source']=p['source']
 return p

def enrich(a,g,mb,fetch,profiles):
 a['mbid']=g['id'];fill(a,'type','Ao vivo' if 'Live' in g.get('secondary-types',[]) else 'Estúdio');cover=f"https://coverartarchive.org/release-group/{g['id']}/front-500";fill(a,'cover',cover)
 if a['cover']!=cover:fill(a,'cover_alt',cover)
 a['metadata_source']=f"https://musicbrainz.org/release-group/{g['id']}"
 fill(a,'genre',', '.join(x['name'] for x in sorted(g.get('genres',[]),key=lambda x:-x.get('count',0))[:3]));links(a,g.get('relations',[]))
 if not a.get('artist_profiles') or not a.get('profile_v3'):
  ps=[]
  for c in g.get('artist-credit',[])[:4]:
   stub=c.get('artist',{});aid=stub.get('id')
   if not aid:continue
   try:
    if aid not in profiles:profiles[aid]=artist_profile(stub,mb,fetch)
    ps.append(profiles[aid])
   except Exception as e:print('Artist unavailable:',e)
  if ps:
   old={p.get('source'):p for p in a.get('artist_profiles',[])}
   a['artist_profiles']=[{**old.get(p.get('source'),{}),**{k:v for k,v in p.items() if v}} for p in ps];a['profile_v2']=True;a['profile_v3']=True
 if not a.get('spotify') and fetch:
  for rel in g.get('relations',[]):
   q=re.fullmatch(r'https://www.wikidata.org/wiki/(Q\d+)',rel.get('url',{}).get('resource',''))
   if q:
    try:
     for v in claim_values(wikidata(fetch,q[1]),'P2205'):
      if isinstance(v,str) and re.fullmatch(r'[A-Za-z0-9]{22}',v):fill(a,'spotify','https://open.spotify.com/album/'+v)
    except Exception as e:print('Optional Spotify Wikidata link:',e)
 if not a.get('album_context') and fetch:
  try:album_context(a,g,fetch)
  except Exception as e:print('Optional album context unavailable:',e)
 params={'release-group':g['id'],'inc':'labels+url-rels+media','limit':100}
 result=mb('release',params);releases=result.get('releases',[])
 for r in releases:
  if r.get('status')=='Official':links(a,r.get('relations',[]))
 if not a.get('spotify'):
  for offset in range(100,min(result.get('release-count',0),300),100):
   try:
    more=mb('release',{**params,'offset':offset}).get('releases',[]);releases+=more
    for r in more:
     if r.get('status')=='Official':links(a,r.get('relations',[]))
    if a.get('spotify'):break
   except Exception as e:print('Additional release links unavailable:',e);break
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

