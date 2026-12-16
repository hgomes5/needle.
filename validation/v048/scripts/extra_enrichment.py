"""Bounded, opt-in supplementary enrichment. Never modifies catalog/agenda.
Provider data stays separate so source attribution and expiry survive UI rendering.
Only explicit approvals (public use of API data/artwork) enable a provider.
"""
import argparse, datetime as dt, json, os, re, time, unicodedata
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import urlencode, urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

BASE=Path(__file__).resolve().parents[1]
PROVIDERS=('discogs','fanart','theaudiodb','lastfm')
TTL={'discogs':5*3600+55*60,'fanart':7*86400,'theaudiodb':7*86400,'lastfm':86400}
ID=re.compile(r'^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$',re.I)
HOSTS={'discogs':{'api.discogs.com'},'fanart':{'webservice.fanart.tv'},'theaudiodb':{'www.theaudiodb.com'},'lastfm':{'ws.audioscrobbler.com'}}
ROLE={'producer':'producers','co-producer':'producers','recorded by':'engineer','engineer':'engineer','recording engineer':'engineer','mixed by':'mixing','mixing':'mixing','mastered by':'mastering','mastering':'mastering'}
FACTS={'label','producers','studio','engineer','mixing','mastering','genre','area','type','begin'}
MANUAL={'qobuz':('qobuz.com',),'bandcamp':('bandcamp.com',),'allmusic':('allmusic.com',),'rym':('rateyourmusic.com',)}

def normal(s):return ''.join(c for c in unicodedata.normalize('NFKD',str(s or '')).casefold() if c.isalnum() and not unicodedata.combining(c))
def clean(s,n=500):return ' '.join(s.split())[:n] if isinstance(s,str) else ''
def url_ok(u,hosts):
 try:
  p=urlparse(u);return p.scheme=='https' and not p.username and not p.password and p.port in (None,443) and any(p.hostname==h or p.hostname.endswith('.'+h) for h in hosts)
 except (ValueError,TypeError,AttributeError):return False

def load(p,default):
 try:return json.loads(p.read_text())
 except (OSError,ValueError):return default

def save(p,value):
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n');tmp.replace(p)

class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None

class Client:
 def __init__(self):self.stats=Counter();self.errors=Counter();self.blocked=set();self.last={};self.deadline=time.monotonic()+210
 def get(self,provider,url,headers=None):
  if provider in self.blocked or time.monotonic()>self.deadline or self.stats[provider]>=60:raise RuntimeError('deferred')
  if not url_ok(url,HOSTS[provider]):raise ValueError('host')
  time.sleep(max(0,1.15-(time.monotonic()-self.last.get(provider,0))));self.last[provider]=time.monotonic();self.stats[provider]+=1
  try:
   with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'needle/0.4.1 (public non-commercial music discovery)','Accept':'application/json',**(headers or {})}),timeout=10) as r:
    if not url_ok(r.geturl(),HOSTS[provider]):raise ValueError('redirect')
    body=r.read(3_000_001)
    if len(body)>3_000_000:raise ValueError('response too large')
    return json.loads(body)
  except HTTPError as e:
   self.errors[provider+':'+str(e.code)]+=1
   if e.code==404:return {}
   if e.code in (401,403,429,502,503):self.blocked.add(provider)
   raise RuntimeError('HTTP '+str(e.code)) from None
  except Exception:self.errors[provider+':request']+=1;raise RuntimeError('request unavailable') from None

def artist_id(p):
 v=str(p.get('source','')).split('/')[-1];return v if ID.fullmatch(v) and url_ok(p.get('source'),{'musicbrainz.org'}) else None

def discogs_match(d,a):
 if normal(d.get('title'))!=normal(a.get('title')):return False
 names=[]
 for x in d.get('artists') or []:
  names.append(re.sub(r'\s+\(\d+\)$','',x.get('anv') or x.get('name') or ''));names.append(x.get('join') or '')
 if normal(' '.join(names))!=normal(a.get('artist')):return False
 # Only matching original-year editions automatically; reissues can have different credits.
 y=str(a.get('date',''))[:4]
 if not y.isdigit() or str(d.get('year'))!=y:return False
 return True

def duration_seconds(value):
 if not isinstance(value,str) or not re.fullmatch(r'\d{1,3}:\d{2}(?::\d{2})?',value.strip()):return None
 parts=list(map(int,value.strip().split(':')))
 if any(x>=60 for x in parts[1:]):return None
 seconds=0
 for part in parts:seconds=seconds*60+part
 return seconds if seconds>0 else None

def duration_text(seconds):
 return f'{seconds//3600}:{seconds//60%60:02}:{seconds%60:02}' if seconds>=3600 else f'{seconds//60}:{seconds%60:02}'

def discogs_track_facts(d):
 # Count actual tracks of this matched edition; never count headings or ambiguous suites.
 rows=d.get('tracklist') or []
 if not isinstance(rows,list):return {}
 tracks=[x for x in rows if isinstance(x,dict) and x.get('type_')!='heading']
 if not tracks or any(not isinstance(x,dict) for x in rows) or any(x.get('type_')!='track' or x.get('sub_tracks') or not clean(x.get('position')) or not clean(x.get('title')) for x in tracks):return {}
 positions=[clean(x['position']).casefold() for x in tracks]
 if len(set(positions))!=len(positions):return {}
 out={'track_count':str(len(tracks))}
 durations=[duration_seconds(x.get('duration')) for x in tracks]
 if all(v is not None for v in durations):out['duration']=duration_text(sum(durations))
 return out

def discogs_fields(d):
 out={};roles={}
 def add(k,v):
  v=clean(v,140)
  if v and v not in roles.setdefault(k,[]):roles[k].append(v)
 for x in d.get('extraartists') or []:
  # Do not turn track-specific or ambiguous roles into album-level credits.
  if x.get('tracks'):continue
  for role in re.split(r',\s*',str(x.get('role',''))):
   k=ROLE.get(role.strip().casefold());
   if k:add(k,re.sub(r'\s+\(\d+\)$','',x.get('anv') or x.get('name') or ''))
 for x in d.get('labels') or []:add('label',x.get('name'))
 for x in d.get('companies') or []:
  if str(x.get('entity_type_name','')).casefold()=='recorded at':add('studio',x.get('name'))
 return {**{k:', '.join(v[:8]) for k,v in roles.items() if v},**discogs_track_facts(d)}

def discogs(client,a,token):
 headers={'Authorization':'Discogs token='+token};ids=[]
 for l in a.get('credit_links') or []:
  u=l.get('url','');m=re.match(r'^/release/(\d+)(?:[-/].*)?$',urlparse(u).path)
  if url_ok(u,{'discogs.com'}) and m:ids.append(m[1])
 if len(ids)<3:
  d=client.get('discogs','https://api.discogs.com/database/search?'+urlencode({'type':'release','artist':a['artist'],'release_title':a['title'],'year':str(a.get('date',''))[:4],'per_page':5}),headers)
  ids += [str(r['id']) for r in d.get('results',[]) if str(r.get('id','')).isdigit()]
 for rid in list(dict.fromkeys(ids))[:3]:
  d=client.get('discogs','https://api.discogs.com/releases/'+rid,headers)
  if not discogs_match(d,a):continue
  raw=discogs_fields(d)
  # Do not combine a different edition's duration and track count.
  if (a.get('track_count') and str(a['track_count'])!=raw.get('track_count')) or (a.get('duration') and duration_seconds(str(a['duration']))!=duration_seconds(raw.get('duration'))):
   raw.pop('duration',None);raw.pop('track_count',None)
  fields={k:v for k,v in raw.items() if not a.get(k)}
  if fields:return {'source':'https://www.discogs.com/release/'+rid,'fields':fields,'edition':clean(d.get('title'))+' · '+str(d.get('year'))}
 return None

def fanart(client,p,key):
 aid=artist_id(p)
 if not aid:return None
 d=client.get('fanart','https://webservice.fanart.tv/v3.2/music/'+aid,{'api-key':key})
 if d.get('mbid') and d['mbid'].lower()!=aid.lower():return None
 if d.get('name') and normal(d['name'])!=normal(p.get('name')):return None
 images=[x for x in d.get('artistthumb') or [] if url_ok(x.get('url'),{'fanart.tv'})]
 def score(x):
  try:return int(x.get('likes',0))
  except (TypeError,ValueError):return 0
 if not images:return None
 x=max(images,key=score);return {'source':'https://fanart.tv/artist/'+aid+'/','photo':{'url':x['url'],'source':'https://fanart.tv/artist/'+aid+'/','license':'Fanart.tv · imagem externa autorizada','author':clean(x.get('artist')) or 'Fanart.tv'}}

def audiodb(client,p,key):
 aid=artist_id(p)
 if not aid:return None
 d=client.get('theaudiodb','https://www.theaudiodb.com/api/v1/json/'+key+'/artist-mb.php?'+urlencode({'i':aid}))
 rows=d.get('artists') or []
 if not rows:
  d=client.get('theaudiodb','https://www.theaudiodb.com/api/v1/json/'+key+'/search.php?'+urlencode({'s':p.get('name','')}));rows=d.get('artists') or []
 for r in rows:
  if str(r.get('strMusicBrainzID','')).lower()!=aid.lower() or normal(r.get('strArtist'))!=normal(p.get('name')):continue
  rid=str(r.get('idArtist',''));source='https://www.theaudiodb.com/artist/'+rid if rid.isdigit() else 'https://www.theaudiodb.com/'
  fields={k:clean(r.get(v)) for k,v in [('area','strCountry'),('genres','strGenre'),('begin','intFormedYear'),('style','strStyle')] if not p.get(k)}
  if not fields.get('begin') and not p.get('begin') and str(r.get('intFormedYear','')).isdigit():fields['begin']=str(r['intFormedYear'])
  fields={k:v for k,v in fields.items() if v};bio=clean(r.get('strBiographyPT') or r.get('strBiographyEN'),1600) if not p.get('bio') or p.get('bio')=='Descrição biográfica ainda não disponível.' or p.get('bio_source')==p.get('source') else ''
  result={'source':source,'fields':fields}
  if bio:result['bio']=bio
  # Only explicitly opted-in external portraits; no copying to repository.
  if url_ok(r.get('strArtistThumb'),{'theaudiodb.com'}) and str(r.get('strCreativeCommons','')).lower() in ('yes','true','1','cc','cc by','cc by-sa'):
   result['photo']={'url':r['strArtistThumb'],'source':source,'license':'TheAudioDB · imagem CC indicada pela fonte','author':'TheAudioDB'}
  return result if fields or bio or result.get('photo') else None
 return None

def audiodb_album(client,a,key):
 gid=a.get('release_group_mbid') or a.get('mbid') or a.get('id');root='https://www.theaudiodb.com/api/v1/json/'+key+'/'
 def matches(d,required_gid=None):
  return [r for r in d.get('album') or [] if isinstance(r,dict) and (not required_gid or str(r.get('strMusicBrainzID','')).lower()==str(required_gid).lower()) and normal(r.get('strArtist'))==normal(a.get('artist')) and normal(r.get('strAlbum'))==normal(a.get('title')) and str(r.get('intYearReleased'))==str(a.get('date',''))[:4] and str(r.get('idAlbum','')).isdigit()]
 rows=[]
 if ID.fullmatch(str(gid)):
  rows=matches(client.get('theaudiodb',root+'album-mb.php?'+urlencode({'i':gid})),gid)
 # Own provider's search is independent of availability of MusicBrainz.
 if not rows:
  rows=matches(client.get('theaudiodb',root+'searchalbum.php?'+urlencode({'s':a['artist'],'a':a['title']})))
  if ID.fullmatch(str(gid)):rows=[r for r in rows if not ID.fullmatch(str(r.get('strMusicBrainzID',''))) or str(r['strMusicBrainzID']).lower()==str(gid).lower()]
 if len({r['idAlbum'] for r in rows})!=1:return None
 r=rows[0];fields={k:clean(r.get(src)) for k,src in [('label','strLabel'),('genre','strGenre')] if not a.get(k) and clean(r.get(src))}
 if not fields:return None
 # Never infer a complete tracklist from this API (the audit returned one track for Abbey Road).
 return {'source':'https://www.theaudiodb.com/album/'+str(r['idAlbum']),'fields':fields,'edition':clean(r.get('strAlbum'))+' · '+str(r.get('intYearReleased'))}

def lastfm(client,a,key):
 gid=a.get('mbid') or a.get('id');params={'method':'album.getinfo','api_key':key,'format':'json','artist':a['artist'],'album':a['title'],'autocorrect':0}
 if ID.fullmatch(str(gid)):params['mbid']=gid
 r=client.get('lastfm','https://ws.audioscrobbler.com/2.0/?'+urlencode(params)).get('album') or {}
 if normal(r.get('name'))!=normal(a['title']) or normal(r.get('artist'))!=normal(a['artist']):return None
 if r.get('mbid') and ID.fullmatch(str(gid)) and r['mbid'].lower()!=gid.lower():return None
 source=str(r.get('url','')).replace('http://','https://',1)
 if not url_ok(source,{'last.fm'}):return None
 tags=list(dict.fromkeys(clean(x.get('name'),60) for x in (r.get('tags') or {}).get('tag',[]) if isinstance(x,dict)))[:8]
 return {'source':source,'tags':[v for v in tags if v]} if any(tags) else None

def manual_index(catalog,rows):
 """Explicitly verified references only. Never infer audio resolution from format."""
 out={};byid={a['id']:a for a in catalog}
 for r in rows if isinstance(rows,list) else []:
  a=byid.get(r.get('id'));provider=r.get('provider');source=r.get('source','')
  if not a or provider not in MANUAL or not url_ok(source,MANUAL[provider]) or not clean(r.get('permission')):continue
  if normal(a.get('artist'))!=normal(r.get('artist')) or normal(a.get('title'))!=normal(r.get('title')):continue
  v={'source':source,'provider':provider,'edition':clean(r.get('edition')),'fields':{k:clean(val) for k,val in (r.get('fields') or {}).items() if k in FACTS and clean(val)}}
  if provider=='qobuz' and v['edition'] and isinstance(r.get('bits'),int) and r['bits'] in (16,24,32) and isinstance(r.get('khz'),(float,int)) and r['khz'] in (44.1,48,88.2,96,176.4,192,352.8,384):v['audio']={'bits':r['bits'],'khz':r['khz']}
  out.setdefault(a['id'],[]).append(v)
 return out

def build(site,cache,budget,client=None,env=None,now=None,manual=None,target_ids=None,diagnostics=None):
 client=client or Client();env=os.environ if env is None else env;now=int(time.time()) if now is None else now
 catalog=load(site/'data/catalog.json',[]);core=load(site/'core-metadata/index.json',{});agenda=load(site/'data/agenda.json',{});allowed=set(re.split(r'[,\s]+',env.get('EXTRA_ENRICHMENT_PERMITTED_SOURCES','').lower()))
 keys={'discogs':env.get('DISCOGS_TOKEN'),'fanart':env.get('FANART_API_KEY'),'theaudiodb':env.get('THEAUDIODB_API_KEY'),'lastfm':env.get('LASTFM_API_KEY')}
 enabled={p for p in PROVIDERS if p in allowed and keys[p]};st=load(cache,{'albums':{},'artists':{},'checked':{}});albums=st.get('albums',{});artists=st.get('artists',{});checked=st.get('checked',{})
 def prune(obj):return {id:{p:v for p,v in rec.items() if p in enabled and v.get('expires_at',0)>now} for id,rec in obj.items() if isinstance(rec,dict)}
 albums=prune(albums);artists=prune(artists);stats=Counter();fail=Counter();hits=Counter();date=dt.datetime.fromtimestamp(now,ZoneInfo('Europe/Lisbon')).date();prio={}
 for d,v in agenda.items():
  try:delta=(dt.date.fromisoformat(d)-date).days;rank=(0 if delta==0 else 1 if delta==1 else 2 if 1<delta<=3 else 3 if -3<=delta<0 else 4,abs(delta));prio[v['id']]=min(prio.get(v['id'],(5,99999)),rank)
  except (ValueError,TypeError,KeyError):continue
 # Each provider has independent due state. Missing sources retry after 1 day, transient errors next run.
 def due(kind,id,p):
  return p not in getattr(client,'blocked',set()) and (p=='discogs' and p not in albums.get(id,{}) or checked.get(kind+'|'+id+'|'+p,0)<=now)
 def task(kind,id,p,target,fn):
  try:
   v=fn();stats[p]+=1
   # Review-only Discogs results are not published or persisted. Do not suppress the next publication lookup.
   if not (target_ids is not None and p=='discogs'):checked[kind+'|'+id+'|'+p]=now+(TTL[p] if v else 86400)
   if v:target.setdefault(id,{})[p]={**v,'provider':p,'checked_at':now,'expires_at':now+TTL[p]};hits[kind+'|'+p]+=1
  except Exception as e:fail[p]+=1;print('Extra enrichment:',p,id,type(e).__name__,flush=True)
 def profiles(a):
  combined={artist_id(x):x for x in (a.get('artist_profiles') or [])+(a.get('artist_fallback') or []) if isinstance(x,dict) and artist_id(x)}
  for x in core.get(a['id'],{}).get('profiles',[]):
   if artist_id(x):combined[artist_id(x)]={**combined.get(artist_id(x),{}),**x}
  return list(combined.values())
 def album_data(a):
  c=core.get(a['id'],{});return {**a,**c.get('fields',{}),**({'release_group_mbid':c['group']} if c.get('group') else {})}
 def missing(a):return any(p in enabled and due('album',a['id'],p) for p in ('discogs','lastfm')) or ('theaudiodb' in enabled and not album_data(a).get('label') and due('album',a['id'],'theaudiodb')) or any(artist_id(x) and any(p in enabled and due('artist',artist_id(x),p) for p in ('fanart','theaudiodb')) for x in profiles(a))
 def next_due(a):
  times=[checked.get('album|'+a['id']+'|'+p,0) for p in ('discogs','lastfm') if p in enabled and due('album',a['id'],p)]
  for x in profiles(a):
   aid=artist_id(x)
   if aid:times.extend(checked.get('artist|'+aid+'|'+p,0) for p in ('fanart','theaudiodb') if p in enabled and due('artist',aid,p))
  return min(times or [0])
 candidates=[a for a in catalog if (a['id'] in target_ids if target_ids is not None else missing(a))];candidates.sort(key=lambda a:(prio.get(a['id'],(5,99999)),next_due(a),a['id']))
 for a in candidates[:budget]:
  for p,fn in [('discogs',discogs),('lastfm',lastfm)]:
   if p in enabled and due('album',a['id'],p):task('album',a['id'],p,albums,lambda:fn(client,album_data(a),keys[p]))
  if 'theaudiodb' in enabled and not album_data(a).get('label') and due('album',a['id'],'theaudiodb'):
   task('album',a['id'],'theaudiodb',albums,lambda:audiodb_album(client,album_data(a),keys['theaudiodb']))
  for x in profiles(a)[:4]:
   aid=artist_id(x)
   if not aid:continue
   for p,fn in [('fanart',fanart),('theaudiodb',audiodb)]:
    if p in enabled and due('artist',aid,p):
     task('artist',aid,p,artists,lambda:fn(client,x,keys[p]))
 # Persist only non-Discogs data in Actions cache; no secrets or raw responses.
 public={'albums':albums,'artists':artists,'manual':manual_index(catalog,manual if manual is not None else load(BASE/'scripts/extra_verified.json',[]))}
 save(site/'enrichment-extra/index.json',public)
 save(cache,{'albums':{k:{p:v for p,v in r.items() if p!='discogs'} for k,r in albums.items()},'artists':artists,'checked':{k:v for k,v in checked.items() if v>now-30*86400}})
 if diagnostics is not None:diagnostics.update(enabled=sorted(enabled),attempted_ids=[a['id'] for a in candidates[:budget]],requests=dict(getattr(client,'stats',{})),failures=dict(fail),http_failures=dict(getattr(client,'errors',{})),blocked=sorted(getattr(client,'blocked',set())),without_artist_id=sum(not profiles(a) for a in candidates[:budget]),hits=dict(hits))
 print('Extra enrichment health:',json.dumps({'enabled':sorted(enabled),'attempted':min(budget,len(candidates)),'requests':dict(getattr(client,'stats',{})),'checked':dict(stats),'failures':dict(fail),'albums':{p:sum(p in r for r in albums.values()) for p in PROVIDERS},'artists':{p:sum(p in r for r in artists.values()) for p in PROVIDERS}},ensure_ascii=False),flush=True);return public

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--budget',type=int,default=10);a=p.parse_args();build(BASE/'site',BASE/'.needle-cache/extra-enrichment.json',max(0,min(a.budget,30)))
