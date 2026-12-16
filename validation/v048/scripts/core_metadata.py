"""Independent, bounded enrichment of verified release groups, releases and artists.
Published index only; never alters selection or user data. MusicBrainz and Wikimedia
are queried by identity, not by guessing profile URLs. No scraping of RYM.
"""
import argparse, datetime as dt, json, os, re, time
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode, urlparse, unquote, quote, parse_qs
from urllib.request import Request, build_opener
from urllib.error import HTTPError
from zoneinfo import ZoneInfo
from extra_enrichment import normal, clean, load, save, ID, url_ok, NoRedirect
BASE=Path(__file__).resolve().parents[1]
REFRESH_REVISION=2
MB='https://musicbrainz.org'; LB='https://api.listenbrainz.org'
SOCIAL={'instagram.com':'instagram','facebook.com':'facebook','twitter.com':'twitter','x.com':'twitter','youtube.com':'youtube','youtu.be':'youtube','tiktok.com':'tiktok','bsky.app':'bluesky','soundcloud.com':'soundcloud','bandcamp.com':'bandcamp'}
ROLE={'producer':'producers','co-producer':'producers','recording':'engineer','recording engineer':'engineer','engineer':'engineer','mix':'mixing','mixing':'mixing','mastering':'mastering'}

def valid_id(v):return isinstance(v,str) and bool(ID.fullmatch(v))
def host(u):return (urlparse(u).hostname or '').lower() if isinstance(u,str) else ''
def strings(items):return ', '.join(dict.fromkeys(x for x in items if x))
def positive(x):return isinstance(x,int) and not isinstance(x,bool) and x>0

def duration(ms):
 sec=(ms+500)//1000;return f'{sec//3600}:{sec//60%60:02}:{sec%60:02}' if sec>=3600 else f'{sec//60}:{sec%60:02}'

def credit_name(obj):
 return ''.join((x.get('name') or (x.get('artist') or {}).get('name') or '')+(x.get('joinphrase') or '') for x in obj.get('artist-credit',[]) if isinstance(x,dict))

def mb_url(kind,id):return f'{MB}/{kind}/{id}'

def exact(a,obj):return normal(a.get('title'))==normal(obj.get('title')) and normal(a.get('artist'))==normal(credit_name(obj))

def mb_route(url):
 if host(url)!='musicbrainz.org':return None
 parsed=urlparse(url)
 if 'query' in parse_qs(parsed.query):return 'search'
 if re.fullmatch(r'/ws/2/[^/]+/[0-9a-fA-F-]{36}/?',parsed.path):return 'lookup'
 return 'browse'

def mb_blocked(c,route):
 return 'musicbrainz.org' in getattr(c,'blocked',set()) or 'musicbrainz.org:'+route in getattr(c,'blocked',set())

class Client:
 def __init__(self):self.stats=Counter();self.errors=Counter();self.blocked=set();self.last={};self.deadline=time.monotonic()+390;self.memo={};self.block_reasons={};self.mb_requests=Counter();self.mb_success=Counter();self.mb_failures=Counter();self.mb_retries=Counter();self.mb_recovered=Counter()
 def get(self,url,payload=None,_retry=False):
  cache_key=(url,json.dumps(payload,sort_keys=True) if payload is not None else '')
  if cache_key in self.memo:return self.memo[cache_key]
  h=host(url)
  if not (h in ('musicbrainz.org','www.wikidata.org','api.listenbrainz.org') or h=='www.qobuz.com' and qobuz_enabled() or re.fullmatch(r'[a-z-]+\.wikipedia\.org',h)):raise ValueError('host')
  if not url_ok(url,{h}):raise ValueError('url')
  route=mb_route(url);circuit=h+':'+route if route else h
  if circuit in self.blocked:raise RuntimeError(f'{circuit} suspended ({self.block_reasons.get(circuit, "provider error")})')
  if h in self.blocked:raise RuntimeError(f'{h} suspended ({self.block_reasons.get(h, "provider error")})')
  if time.monotonic()>self.deadline or sum(self.stats.values())>=250 or (route and getattr(self,'field_first',False) and self.stats[h]>=36):raise RuntimeError(f'{h} deferred: batch budget')
  time.sleep(max(0,(2.2 if h=='musicbrainz.org' else 1.15 if h=='api.listenbrainz.org' else .5)-(time.monotonic()-self.last.get(h,0))));self.last[h]=time.monotonic();self.stats[h]+=1
  if route:self.mb_requests[route]+=1
  try:
   contact=os.environ.get('GITHUB_SERVER_URL','https://github.com')+'/'+os.environ.get('GITHUB_REPOSITORY','needle')
   headers={'User-Agent':'needle/0.4.8 (non-commercial album discovery; '+contact+')','Accept':'application/json'}
   if h=='api.listenbrainz.org' and os.environ.get('LISTENBRAINZ_TOKEN'):headers['Authorization']='Token '+os.environ['LISTENBRAINZ_TOKEN']
   if h=='www.qobuz.com':headers['X-App-Id']=os.environ['QOBUZ_APP_ID']
   if payload is not None:headers['Content-Type']='application/json'
   with build_opener(NoRedirect()).open(Request(url,data=json.dumps(payload).encode() if payload is not None else None,headers=headers),timeout=10) as r:
    body=r.read(8_000_001)
    if len(body)>8_000_000:raise ValueError('large response')
    value=json.loads(body);self.memo[cache_key]=value
    if route:self.mb_success[route]+=1
    return value
  except HTTPError as e:
   self.errors[h+':'+str(e.code)]+=1
   if route:self.mb_failures[route+':'+str(e.code)]+=1
   if e.code==404:return {}
   explicit_limit=e.code==429
   retry_after=e.headers.get('Retry-After') if e.headers else None
   if route and e.code in (500,502,503,504) and not explicit_limit:
    # Retry only once per request, at most three retries per route per process.
    # All actual requests remain subject to the same host rate and batch budget.
    delay=12
    if retry_after:
     try:delay=max(delay,float(retry_after))
     except ValueError:
      from email.utils import parsedate_to_datetime
      try:delay=max(delay,(parsedate_to_datetime(retry_after)-dt.datetime.now(dt.timezone.utc)).total_seconds())
      except (ValueError,TypeError,OverflowError):delay=3600
     print(f'::warning::MusicBrainz Retry-After: {retry_after}; minimum delay {delay:.1f}s',flush=True)
    if not _retry and self.mb_retries[route]<3 and time.monotonic()+delay+11<self.deadline and sum(self.stats.values())<250:
     self.mb_retries[route]+=1
     print(f'::warning::MusicBrainz {route} HTTP {e.code}; retry after {delay}s',flush=True)
     time.sleep(delay)
     value=self.get(url,payload,_retry=True)
     if cache_key in self.memo:self.mb_recovered[route]+=1
     return value
    # Persistent failure is isolated to the operation, not the whole host.
    scope=h if retry_after else circuit
    self.blocked.add(scope);self.block_reasons[scope]=f'HTTP {e.code}: retry exhausted or deferred'
    print(f'::warning::{circuit} suspended for this run: HTTP {e.code}',flush=True)
   elif e.code in (401,403,429,503):
    self.blocked.add(h);self.block_reasons[h]=f'HTTP {e.code}';print(f'::warning::{h} suspended for this run: HTTP {e.code}',flush=True)
   raise RuntimeError(f'{h} HTTP {e.code}') from None
  except Exception as e:
   self.errors[h+':request']+=1
   if route:self.mb_failures[route+':request']+=1
   raise RuntimeError(f'{h} unavailable') from e
 def mb(self,kind,id=None,**params):return self.get(MB+'/ws/2/'+kind+('/'+id if id else '')+'?'+urlencode({'fmt':'json',**params}))

def safe_get(fn,default,errors):
 try:return fn()
 except Exception as e:errors.append(str(e)[:120]);return default

def hints(a,seed):
 for value in [seed.get('group'),a.get('release_group_mbid'),a.get('mbid'),a.get('id'),a.get('source'),a.get('mb_source'),a.get('musicbrainz'),a.get('metadata_source')]:
  if valid_id(value):yield value
  elif isinstance(value,str) and url_ok(value,{'musicbrainz.org'}):
   m=re.fullmatch(r'/release-group/([^/]+)/?',urlparse(value).path)
   if m and valid_id(m[1]):yield m[1]

def recover_group_from_track(c,a,errors):
 # The documented ListenBrainz mapping requires a real recording title and token;
 # it is not an album-name search. No guessed tracks or unauthenticated requests.
 if not os.environ.get('LISTENBRAINZ_TOKEN') or mb_blocked(c,'lookup'):return {}
 tracks=a.get('tracks') or []
 title=next((clean(t.get('title'),300) for t in tracks if isinstance(t,dict) and clean(t.get('title'),300)),None) if isinstance(tracks,list) else None
 if not title:return {}
 mapping=safe_get(lambda:c.get(LB+'/1/metadata/lookup/?'+urlencode({'artist_name':a['artist'],'recording_name':title,'release_name':a['title']})),{},errors)
 if not isinstance(mapping,dict) or normal(mapping.get('artist_credit_name'))!=normal(a['artist']) or normal(mapping.get('release_name'))!=normal(a['title']) or normal(mapping.get('recording_name'))!=normal(title) or not valid_id(mapping.get('release_mbid')):return {}
 rid=mapping['release_mbid']
 r=safe_get(lambda:c.mb('release',rid,inc='artist-credits+release-groups'),{},errors)
 gid=(r.get('release-group') or {}).get('id')
 if r.get('id')!=rid or not exact(a,r) or not valid_id(gid):return {}
 g=safe_get(lambda:c.mb('release-group',gid,inc='artist-credits+releases+genres+url-rels'),{},errors)
 year=str(a.get('date',''))[:4]
 if g.get('id')==gid and exact(a,g) and year.isdigit() and str(g.get('first-release-date',''))[:4]==year:return g
 return {}

def group(c,a,seed,errors):
 if mb_blocked(c,'lookup'):return {}
 for gid in list(dict.fromkeys(hints(a,seed)))[:4]:
  r=safe_get(lambda:c.mb('release-group',gid,inc='artist-credits+releases+genres+url-rels'),{},errors)
  if exact(a,r) and r.get('id')==gid:return r
 recovered=recover_group_from_track(c,a,errors)
 if recovered:return recovered
 if mb_blocked(c,'search') or mb_blocked(c,'lookup') or (getattr(c,'field_first',False) and any(hints(a,seed))):return {}
 # Exact title and full artist credit; never select ambiguous groups by score alone.
 esc=lambda x:str(x).replace('\\','\\\\').replace('"','\\"')
 q='releasegroup:"'+esc(a['title'])+'" AND artist:"'+esc(a['artist'])+'"'
 results=c.mb('release-group',query=q,limit=20).get('release-groups',[])
 year=str(a.get('date',''))[:4]
 matches=[r for r in results if valid_id(r.get('id')) and exact(a,r) and (not year.isdigit() or str(r.get('first-release-date',''))[:4]==year)]
 if len(matches)!=1:return {}
 return c.mb('release-group',matches[0]['id'],inc='artist-credits+releases+genres+url-rels')

def release_rank(r,first):
 date=str(r.get('date') or '9999'); formats=[x.get('format') for x in r.get('media',[])]
 return (r.get('status')!='Official',date[:4]!=str(first)[:4],date,not any(x=='Digital Media' for x in formats),str(r.get('id')))

def release_fields(r):
 fields={};tracks=[];media=r.get('media') or [];expected=0;complete=True
 for m in media:
  rows=m.get('tracks') or [];count=m.get('track-count')
  if not isinstance(count,int) or count!=len(rows):complete=False
  expected+=count if isinstance(count,int) else len(rows)
  for t in rows:
   ms=t.get('length')
   if not positive(ms):ms=(t.get('recording') or {}).get('length')
   if not positive(ms):ms=None
   tracks.append({'disc':m.get('position',1),'number':str(t.get('number') or t.get('position') or ''),'title':clean(t.get('title') or (t.get('recording') or {}).get('title'),300),'ms':ms})
 if expected:fields['track_count']=str(expected)
 if complete and tracks and all(positive(t['ms']) for t in tracks):fields['duration']=duration(sum(t['ms'] for t in tracks))
 labels=strings((x.get('label') or {}).get('name') for x in r.get('label-info',[]) if (x.get('label') or {}).get('name') not in ('[no label]','[unknown]'))
 if labels:fields['label']=labels
 genres=strings(x.get('name') for x in r.get('genres',[])[:8])
 if genres:fields['genre']=genres
 roles={}
 for rel in r.get('relations',[]):
  if rel.get('ended'):continue
  k=ROLE.get(rel.get('type'))
  if k and rel.get('artist'):roles.setdefault(k,[]).append(rel['artist'].get('name'))
  if rel.get('type')=='recorded at' and rel.get('place'):roles.setdefault('studio',[]).append(rel['place'].get('name'))
 fields.update({k:strings(v) for k,v in roles.items() if strings(v)})
 return fields,tracks if complete else []

def url_relations(p,relations):
 for r in relations or []:
  u=(r.get('url') or {}).get('resource');typ=r.get('type','')
  if r.get('ended') or not isinstance(u,str):continue
  if u.startswith('http://'):u='https://'+u[7:]
  h=host(u)
  if not h or not url_ok(u,{h}):continue
  if typ=='official homepage':p.setdefault('website',u)
  if typ=='wikidata' and h in ('wikidata.org','www.wikidata.org'):p.setdefault('wikidata',u)
  if typ=='wikipedia' and h.endswith('.wikipedia.org'):p.setdefault('wiki',u)
  for domain,key in SOCIAL.items():
   if not (h==domain or h.endswith('.'+domain)):continue
   if typ not in ('social network','youtube','soundcloud','bandcamp','official homepage','streaming','free streaming','purchase for download','patreon'):continue
   path=urlparse(u).path.rstrip('/')
   if not path and key!='bandcamp':continue
   if key=='youtube' and (path.startswith('/watch') or path.startswith('/shorts') or h=='youtu.be'):continue
   if key=='bandcamp' and path.startswith(('/album/','/track/')):continue
   if key=='instagram' and path.startswith(('/p/','/reel/','/stories/')):continue
   if key=='twitter' and '/status/' in path:continue
   p[key]=u
 return p

def wiki_bio(c,p,errors):
 links={}
 if p.get('wiki'):
  u=p['wiki'];links[host(u).split('.')[0]]=u
 q=str(p.get('wikidata','')).rstrip('/').split('/')[-1]
 if not re.fullmatch(r'Q\d+',q) and not links:
  aid=str(p.get('source','')).split('/')[-1]
  if valid_id(aid) and p.get('name'):
   # Resolve a missing Wikidata relation by name, but accept ONLY a matching P434 identifier.
   req={'action':'wbsearchentities','search':p['name'],'language':'en','format':'json','limit':6,'type':'item'}
   search=safe_get(lambda:c.get('https://www.wikidata.org/w/api.php?'+urlencode(req)),{},errors)
   ids=[r['id'] for r in search.get('search',[]) if re.fullmatch(r'Q\d+',str(r.get('id','')))]
   if ids:
    req={'action':'wbgetentities','ids':'|'.join(ids),'props':'claims','format':'json'}
    entities=safe_get(lambda:c.get('https://www.wikidata.org/w/api.php?'+urlencode(req)),{},errors).get('entities',{})
    matches=[qid for qid,entity in entities.items() if any(claim.get('rank')!='deprecated' and claim.get('mainsnak',{}).get('datavalue',{}).get('value')==aid for claim in entity.get('claims',{}).get('P434',[]))]
    if len(matches)==1:q=matches[0];p['wikidata']='https://www.wikidata.org/wiki/'+q
 if re.fullmatch(r'Q\d+',q):
  d=safe_get(lambda:c.get('https://www.wikidata.org/w/api.php?'+urlencode({'action':'wbgetentities','ids':q,'props':'sitelinks|claims','format':'json'})),{},errors)
  e=d.get('entities',{}).get(q,{})
  artist_ids=[claim.get('mainsnak',{}).get('datavalue',{}).get('value') for claim in e.get('claims',{}).get('P434',[]) if claim.get('rank')!='deprecated']
  if artist_ids and p['source'].split('/')[-1] not in artist_ids:return
  for lang in ('pt','en'):
   t=e.get('sitelinks',{}).get(lang+'wiki',{}).get('title')
   if t:links[lang]='https://'+lang+'.wikipedia.org/wiki/'+quote(t.replace(' ','_'))
  # Official account claims from the already linked Wikidata entity.
  for prop,base,key in [('P2003','https://www.instagram.com/','instagram'),('P2013','https://www.facebook.com/','facebook'),('P2002','https://x.com/','twitter'),('P2397','https://www.youtube.com/channel/','youtube'),('P7085','https://www.tiktok.com/@','tiktok')]:
   for claim in e.get('claims',{}).get(prop,[]):
    v=claim.get('mainsnak',{}).get('datavalue',{}).get('value')
    if claim.get('rank')!='deprecated' and isinstance(v,str) and re.fullmatch(r'[\w.\-]+',v):
     if not p.get(key):p[key]=base+v;p.setdefault('social_sources',{})[key]=p['wikidata']
     break
 for lang in dict.fromkeys(['pt','en',*links]):
  u=links.get(lang)
  if not u or not url_ok(u,{lang+'.wikipedia.org'}):continue
  title=unquote(urlparse(u).path.removeprefix('/wiki/')).replace('_',' ')
  if not title:continue
  params={'action':'query','format':'json','formatversion':2,'redirects':1,'prop':'extracts|pageprops|info','inprop':'url','exintro':1,'explaintext':1,'exsentences':4,'titles':title}
  d=safe_get(lambda:c.get('https://'+lang+'.wikipedia.org/w/api.php?'+urlencode(params)),{},errors)
  for page in d.get('query',{}).get('pages',[]):
   pp=page.get('pageprops',{});bio=clean(page.get('extract'),1100)
   if 'missing' in page or 'disambiguation' in pp or (re.fullmatch(r'Q\d+',q) and pp.get('wikibase_item')!=q):continue
   if bio:
    p.update({'wiki':page.get('fullurl') or u,'bio':bio,'bio_source':page.get('fullurl') or u,'bio_license':'Excerto da Wikipédia · CC BY-SA 4.0'+(' · em inglês' if lang=='en' else '')});return

def artist_profile(c,x,seed,errors):
 aid=x.get('id');name=x.get('name')
 if not valid_id(aid):return {}
 p={'name':name,'source':mb_url('artist',aid),'social_source':mb_url('artist',aid)}
 if not seed.get('source') or seed.get('source')==p['source']:p.update(seed)
 if getattr(c,'field_first',False) and not p.get('bio') and (p.get('wiki') or p.get('wikidata') or p.get('identity_source')):wiki_bio(c,p,errors)
 d={} if mb_blocked(c,'lookup') or (getattr(c,'field_first',False) and p.get('bio') and any(p.get(k) for k in SOCIAL.values())) else safe_get(lambda:c.mb('artist',aid,inc='url-rels+genres'),{},errors)
 if d.get('id')==aid:
  for k,v in [('name',d.get('name')),('type',d.get('type')),('area',(d.get('begin-area') or d.get('area') or {}).get('name')),('begin',(d.get('life-span') or {}).get('begin')),('end',(d.get('life-span') or {}).get('end')),('genres',strings(x.get('name') for x in d.get('genres',[])[:8]))]:
   if v:p[k]=v
  url_relations(p,d.get('relations'))
 if not p.get('bio') or p.get('bio_source')==p.get('source') or (p.get('bio_license') and not getattr(c,'field_first',False)):wiki_bio(c,p,errors)
 return p

def lb_artist_seeds(a,r,gid):
 # ListenBrainz exposes the MusicBrainz identity and relations from its metadata cache.
 # Do not accept artist-name-only matches or a different release-group/year.
 group=r.get('release_group') or {};credit=r.get('artist') or {}
 if normal(group.get('name'))!=normal(a.get('title')) or normal(credit.get('name'))!=normal(a.get('artist')):return []
 year=str(a.get('date',''))[:4]
 if not year.isdigit() or str(group.get('date',''))[:4]!=year:return []
 rows=credit.get('artists') or []
 if not isinstance(rows,list) or not rows or len(rows)>6:return []
 if any(not isinstance(x,dict) or not valid_id(x.get('artist_mbid')) or not clean(x.get('name')) for x in rows):return []
 if normal(''.join(x['name']+(x.get('join_phrase') or '') for x in rows))!=normal(a.get('artist')):return []
 out=[]
 for x in rows:
  aid=x['artist_mbid'];src=LB+'/1/metadata/release_group/?'+urlencode({'release_group_mbids':gid,'inc':'artist release tag'})
  p={'name':x['name'],'source':mb_url('artist',aid),'identity_source':src,'social_source':src}
  for k,v in [('area',x.get('area')),('type',x.get('type')),('begin',str(x['begin_year']) if isinstance(x.get('begin_year'),int) else None)]:
   if v:p[k]=v
  rels=x.get('rels') or {}
  if isinstance(rels,dict):
   url_relations(p,[{'type':k,'url':{'resource':v}} for k,values in rels.items() for v in (values if isinstance(values,list) else [values]) if isinstance(v,str)])
  out.append(p)
 return out

def lb_data(c,gid,errors,album=None):
 d=safe_get(lambda:c.get(LB+'/1/metadata/release_group/?'+urlencode({'release_group_mbids':gid,'inc':'artist release tag'})),{},errors)
 r=d.get(gid,{}) if isinstance(d,dict) else {};tags=(r.get('tag') or {}).get('release_group') or []
 tags=[x for x in tags if isinstance(x,dict) and x.get('genre_mbid') and clean(x.get('tag'))]
 tags.sort(key=lambda x:x.get('count') if isinstance(x.get('count'),int) else 0,reverse=True)
 out={'tags':list(dict.fromkeys(clean(x['tag'],60) for x in tags))[:8],'source':'https://listenbrainz.org/album/'+gid+'/' }
 if album:
  out['_profiles']=lb_artist_seeds(album,r,gid)
  if out['_profiles']:
   # Cover-art release ID is an edition hint, never a verified tracklist.
   out['_release_ids']=list(dict.fromkeys(x.get('caa_release_mbid') for x in (r.get('release') or {},r.get('release_group') or {}) if valid_id(x.get('caa_release_mbid'))))
 rows=safe_get(lambda:c.get(LB+'/1/popularity/release-group',{'release_group_mbids':[gid]}),[],errors)
 for row in rows if isinstance(rows,list) else []:
  if row.get('release_group_mbid')!=gid:continue
  for src,dst in [('total_listen_count','listens'),('total_user_count','listeners')]:
   v=row.get(src)
   if isinstance(v,int) and not isinstance(v,bool) and v>=0:out[dst]=v
 return out

def seed_for(a,seeds):
 y=str(a.get('date',''))[:4]
 return next((s for s in seeds if normal(s['title'])==normal(a.get('title')) and normal(s['artist'])==normal(a.get('artist')) and str(s['year'])==y),{})

def release_formats(result,fields,sources,releases,group_id):
 formats=[]
 for r in releases:
  if r.get('status')!='Official' or not valid_id(r.get('id')):continue
  for m in r.get('media',[]):
   f=clean(m.get('format'),100)
   if f:formats.append(f)
   if f=='CD':result.setdefault('cd_source',mb_url('release',r['id']))
 if formats:
  fields['release_formats']=strings(formats);sources['release_formats']=mb_url('release-group',group_id)

def streaming_links(result,relations):
 links=result.setdefault('links',{})
 for rel in relations:
  if rel.get('ended'):continue
  u=(rel.get('url') or {}).get('resource')
  if not isinstance(u,str):continue
  if url_ok(u,{'open.spotify.com'}) and re.fullmatch(r'/(?:intl-[a-z]{2}(?:-[a-z]{2})?/)?album/[A-Za-z0-9]{22}/?',urlparse(u).path):links.setdefault('spotify',u)
  if url_ok(u,{'tidal.com','listen.tidal.com'}) and re.fullmatch(r'/(?:browse/)?album/\d+/?',urlparse(u).path):links.setdefault('tidal',u)

def qobuz_enabled():
 return bool(os.environ.get('QOBUZ_APP_ID')) and os.environ.get('QOBUZ_METADATA_AUTHORIZED','').lower()=='true'

def qobuz_resolution(c,a,fields):
 if not qobuz_enabled():return None
 r=c.get('https://www.qobuz.com/api.json/0.2/album/search?'+urlencode({'query':a['artist']+' '+a['title'],'limit':25}))
 matches=[];year=str(a.get('date',''))[:4]
 for v in (r.get('albums') or {}).get('items',[]):
  if normal(v.get('title'))!=normal(a['title']) or normal((v.get('artist') or {}).get('name'))!=normal(a['artist']):continue
  date=str(v.get('release_date_original') or v.get('release_date_stream') or '')
  if not year.isdigit() or date[:4]!=year:continue
  count=str(fields.get('track_count') or a.get('track_count') or '')
  if not count.isdigit() or str(v.get('tracks_count'))!=count:continue
  bits=v.get('maximum_bit_depth');khz=v.get('maximum_sampling_rate');source=v.get('url')
  if isinstance(source,str) and source.startswith('http://www.qobuz.com/'):source='https://'+source[len('http://'):]
  if not url_ok(source,{'qobuz.com'}) or '/album/' not in urlparse(source).path or bits not in (16,24,32) or khz not in (44.1,48,88.2,96,176.4,192,352.8,384):continue
  matches.append({'bits':bits,'khz':khz,'edition':'Qobuz · máximo indicado para a edição '+date,'source':source,'method':'qobuz_api'})
 return matches[0] if len(matches)==1 else None

def enrich(c,a,seed,previous,apple_client=None,now=None,apple_prepared=False):
 errors=[]
 if apple_client is not None:
  import field_metadata
  import copy
  previous=copy.deepcopy(previous)
  if not apple_prepared:
   status=field_metadata.fill({**a,**seed.get('fields',{})},previous,apple_client,now if now is not None else int(time.time()))
   apple_client.outcomes[status]+=1
  # Resolve known IDs through ListenBrainz before spending the MusicBrainz budget.
  gid=next(iter(dict.fromkeys(hints(a,{'group':previous.get('group') or seed.get('group')}))),None)
  if valid_id(gid) and not previous.get('profiles'):
   lb=lb_data(c,gid,errors,a);profiles=lb.pop('_profiles',[]);lb.pop('_release_ids',None)
   if profiles:previous['profiles']=profiles;previous['group']=gid
   if lb.get('tags') or 'listens' in lb:previous['listenbrainz']=lb
  # No MusicBrainz request is required for a verified factual pair. Still use
  # it to fill missing label/credits, but don't replace a complete Apple edition.
  if previous.get('apple_edition') and previous.get('fields',{}).get('duration') and previous.get('fields',{}).get('track_count'):
   previous['keep_apple_pair']=True
 needs_group=apple_client is None or not all((previous.get('fields',{}).get(k) or a.get(k)) for k in ('label','duration','track_count')) or not previous.get('profiles') or not previous.get('links') or not any(previous.get('fields',{}).get(k) or a.get(k) for k in ('producers','engineer','mastering','mixing','studio'))
 g=safe_get(lambda:group(c,{**a,**({'tracks':previous['tracks']} if previous.get('tracks') else {}),**({'release_group_mbid':previous['group']} if valid_id(previous.get('group')) else {})},seed,errors),{},errors) if needs_group else {}
 # Preserve verified previous facts on transient failures, but never mix tracklists across editions.
 result=dict(previous)
 if not qobuz_enabled() and (result.get('digital_audio') or {}).get('method')=='qobuz_api':result.pop('digital_audio',None)
 fields=dict(result.get('fields',{}));sources=dict(result.get('sources',{}));profiles=result.get('profiles',[])
 if seed:
  result.setdefault('group',seed['group'])
  if seed.get('digital_audio'):result.setdefault('digital_audio',seed['digital_audio'])
  for k,v in seed.get('links',{}).items():result.setdefault('links',{}).setdefault(k,v)
  for k,v in seed.get('fields',{}).items():fields.setdefault(k,v);sources.setdefault(k,seed.get('field_sources',{}).get(k,seed['release_source']))
  if not result.get('tracks') and not result.get('keep_apple_pair'):result['tracks']=seed.get('tracks',[]);result['release_source']=seed['release_source']
  if not profiles:profiles=[seed['profile']]
 if g and valid_id(g.get('id')) and exact(a,g):
  gid=g['id'];result['group']=gid
  streaming_links(result,g.get('relations',[]))
  for rel in g.get('relations',[]):
   u=(rel.get('url') or {}).get('resource')
   if url_ok(u,{'rateyourmusic.com'}):result['rym']=u;break
  # Group lookup already returns edition IDs; browse is optional for better ranking/formats.
  releases=g.get('releases',[])
  if not mb_blocked(c,'browse') and not result.get('keep_apple_pair'):
   browsed=safe_get(lambda:c.mb('release',**{'release-group':gid,'inc':'media+labels','limit':100}).get('releases',[]),[],errors)
   if browsed:releases=list({r['id']:r for r in [*releases,*browsed] if valid_id(r.get('id'))}.values())
  release_formats(result,fields,sources,releases,gid)
  candidates=sorted([r for r in releases if valid_id(r.get('id')) and normal(r.get('title'))==normal(a['title'])],key=lambda r:release_rank(r,g.get('first-release-date')))
  cached_release=(result.get('release_source') or '').rsplit('/',1)[-1]
  preferred=[x for x in (seed.get('release'),cached_release) if valid_id(x)]
  if not candidates and not preferred:
   lb_hint=lb_data(c,gid,errors,a)
   preferred=lb_hint.get('_release_ids',[])
  if preferred:candidates=[*({'id':x} for x in dict.fromkeys(preferred)),*[r for r in candidates if r['id'] not in preferred]]
  chosen=None;best=-1
  for item in candidates[:(1 if result.get('keep_apple_pair') else 4)]:
   r=safe_get(lambda:c.mb('release',item['id'],inc='artist-credits+recordings+labels+release-groups+artist-rels+place-rels+url-rels+genres'),{},errors)
   if r.get('id')!=item['id'] or not exact(a,r) or (r.get('release-group') or {}).get('id')!=gid:continue
   if r.get('status') in ('Bootleg','Promotion','Pseudo-Release','Withdrawn','Cancelled'):continue
   rf,tracks=release_fields(r);src=mb_url('release',r['id'])
   if not rf:continue
   # Prefer a complete official original-year release. A reissue is a fallback, not an automatic upgrade.
   first=str(g.get('first-release-date') or '')[:4];original=bool(first and str(r.get('date') or '')[:4]==first)
   quality=8*bool(rf.get('duration'))+4*bool(tracks)+2*bool(rf.get('label'))+bool(rf.get('track_count'))
   quality+=16*original+32*(r.get('status')=='Official')
   if quality>best:chosen=(r,rf,tracks,src);best=quality
   if rf.get('duration') and rf.get('label') and tracks and original and r.get('status')=='Official':break
  if chosen:
   r,rf,tracks,src=chosen
   if result.get('keep_apple_pair'):
    # Do not merge technical credits from a release whose track facts conflict.
    if any(rf.get(k)!=fields.get(k) for k in ('duration','track_count')):
     rf={};tracks=[]
    else:rf={k:v for k,v in rf.items() if k not in ('duration','track_count')};tracks=[]
   release_formats(result,fields,sources,[*releases,r],gid)
   streaming_links(result,r.get('relations',[]))
   for rel in r.get('relations',[]):
    u=(rel.get('url') or {}).get('resource')
    if url_ok(u,{'rateyourmusic.com'}):result['rym']=u;break
   old_src=result.get('release_source');old_complete=bool(result.get('tracks') and fields.get('duration'))
   new_complete=bool(tracks and rf.get('duration'))
   # Never overwrite a complete verified edition with a different incomplete one.
   if not old_complete or new_complete or old_src==src:
    if tracks and (new_complete or not old_complete):
     for k in ('duration','track_count'):fields.pop(k,None);sources.pop(k,None)
     if old_src and old_src!=src:
      for k in ('label','producers','studio','engineer','mixing','mastering'):
       if sources.get(k)==old_src:fields.pop(k,None);sources.pop(k,None)
     result['tracks']=tracks;result['release_source']=src
    elif result.get('tracks'):rf={k:v for k,v in rf.items() if k not in ('duration','track_count')}
    for k,v in rf.items():fields[k]=v;sources[k]=src
  old={p.get('source'):p for p in profiles};catalog_profiles={p.get('source'):p for p in (a.get('artist_profiles') or a.get('artist_fallback') or []) if isinstance(p,dict)};profiles=[]
  for x in g.get('artist-credit',[])[:6]:
   art=x.get('artist') or {};aid=art.get('id')
   if not valid_id(aid):continue
   src=mb_url('artist',aid);base={**{k:v for k,v in catalog_profiles.get(src,{}).items() if k in ('wiki','wikidata') and v},**old.get(src,{}),**(seed.get('profile',{}) if seed.get('profile',{}).get('source')==src else {})}
   p=artist_profile(c,art,base,errors)
   if p:profiles.append(p)
  genres=strings(x.get('name') for x in g.get('genres',[])[:8]);
  if genres:fields['genre']=genres;sources['genre']=mb_url('release-group',gid)
  lb=lb_data(c,gid,errors,a)
  lb.pop('_profiles',None);lb.pop('_release_ids',None)
  if lb.get('tags') or 'listens' in lb or 'listeners' in lb:result['listenbrainz']={**result.get('listenbrainz',{}),**{k:v for k,v in lb.items() if k!='tags' or v}}
 if not g:
  # A previously matched artist or release-group remains usable when MB is unavailable.
  from extra_enrichment import artist_id
  known_profiles={artist_id(p):p for p in (a.get('artist_profiles') or [])+(a.get('artist_fallback') or [])+profiles if isinstance(p,dict) and artist_id(p)}
  if known_profiles:
   profiles=[artist_profile(c,{'id':aid,'name':p.get('name')},p,errors) for aid,p in list(known_profiles.items())[:6]]
  gid=next(iter(dict.fromkeys(hints(a,{'group':result.get('group') or seed.get('group')}))),None)
  if valid_id(gid):
   lb=lb_data(c,gid,errors,a)
   recovered=lb.pop('_profiles',[]);lb.pop('_release_ids',None)
   if recovered:
    old={p.get('source'):p for p in profiles}
    for p in recovered:
     existing=old.get(p['source'],{})
     # Known verified data wins; use the fallback to fill gaps only.
     merged={**p,**{k:v for k,v in existing.items() if v}}
     if not existing or any(not existing.get(k) and merged.get(k) for k in ('wiki','wikidata','website','instagram')):
      merged=artist_profile(c,{'id':p['source'].split('/')[-1],'name':p['name']},merged,errors)
     old[p['source']]=merged
    profiles=list(old.values());result['group']=gid
   if lb.get('tags') or 'listens' in lb or 'listeners' in lb:result['listenbrainz']={**result.get('listenbrainz',{}),**{k:v for k,v in lb.items() if k!='tags' or v}}
 if not profiles and not g and not mb_blocked(c,'search') and (apple_client is None or any(valid_id(str(p.get('source','')).split('/')[-1]) for p in (a.get('artist_profiles') or []) if isinstance(p,dict))):
  hits=safe_get(lambda:c.mb('artist',query='artist:"'+str(a['artist']).replace('\\','\\\\').replace('"','\\"')+'"',limit=20).get('artists',[]),[],errors)
  matches=[x for x in hits if valid_id(x.get('id')) and normal(x.get('name'))==normal(a.get('artist'))]
  # Name alone does not establish identity for an album; require a matching existing artist MBID.
  known={p.get('source') for p in (a.get('artist_profiles') or []) if isinstance(p,dict)}
  matches=[x for x in matches if mb_url('artist',x['id']) in known]
  if len(matches)==1:
   p=artist_profile(c,matches[0],{},errors)
   if p:profiles=[p]
 if not result.get('digital_audio') and qobuz_enabled():
  v=safe_get(lambda:qobuz_resolution(c,a,fields),None,errors)
  if v:result['digital_audio']=v
 result.pop('keep_apple_pair',None)
 result.update({'fields':fields,'sources':sources,'profiles':profiles,'errors':errors})
 if apple_client is not None:
  prov=result.setdefault('field_provenance',{})
  for k,src in sources.items():
   if k in fields and (k not in prov or prov[k].get('source')!=src):prov[k]={'source':src,'provider':host(src),'checked':now if now is not None else int(time.time())}
 return result

def selection_ready(a,v):
 # A checked, identified album with basic edition facts and documented artist biography.
 # Social accounts, audio resolution and detailed credits are optional, not invented.
 return bool(v.get('refresh_revision')==REFRESH_REVISION and (valid_id(v.get('group')) or v.get('apple_edition')) and all(v.get('fields',{}).get(k) for k in ('label','duration','track_count')) and v.get('profiles') and all(p.get('bio') for p in v['profiles']))

def build(site,cache,budget,client=None,now=None,seeds=None,restart_refresh=False,seen=None,summarize=True,target_ids=None,apple_client=None):
 c=client or Client();now=int(time.time()) if now is None else now
 catalog=load(site/'data/catalog.json',[]);agenda=load(site/'data/agenda.json',{});seeds=load(BASE/'scripts/core_verified.json',[]) if seeds is None else seeds
 old=load(cache,{});identities={a['id']:[normal(a.get('artist')),normal(a.get('title')),str(a.get('date',''))[:4]] for a in catalog};out={k:v for k,v in old.items() if isinstance(v,dict) and k in identities and v.get('identity')==identities[k]}
 if restart_refresh:
  for v in out.values():v.pop('refresh_revision',None)
 date=dt.datetime.fromtimestamp(now,ZoneInfo('Europe/Lisbon')).date();priority={}
 for d,v in agenda.items():
  try:
   delta=(dt.date.fromisoformat(d)-date).days;id=v['id'];rank=(0 if delta==0 else 1 if delta==1 else 2 if -5<=delta<0 else 3 if 0<delta<=7 else 4,abs(delta));priority[id]=min(priority.get(id,(5,999)),rank)
  except (ValueError,TypeError,KeyError):continue
 # Never publish cached data obtained under an opt-in after authorization is disabled.
 if not qobuz_enabled():
  for v in out.values():
   if (v.get('digital_audio') or {}).get('method')=='qobuz_api':v.pop('digital_audio',None)
 # Populate curated entries even if API is unavailable or candidate budget is exhausted.
 for a in catalog:
  seed=seed_for(a,seeds)
  if seed and a['id'] not in out:out[a['id']]={**enrich(OfflineClient(),a,seed,{}),'identity':identities[a['id']]}
  if seed:
   if seed.get('digital_audio'):out[a['id']].setdefault('digital_audio',seed['digital_audio'])
   for k,v in seed.get('links',{}).items():out[a['id']].setdefault('links',{}).setdefault(k,v)
   for k,v in seed.get('fields',{}).items():
    out[a['id']].setdefault('fields',{}).setdefault(k,v);out[a['id']].setdefault('sources',{}).setdefault(k,seed.get('field_sources',{}).get(k,seed['release_source']))
 def due(a):
  v=out.get(a['id'],{});
  if v.get('refresh_revision')!=REFRESH_REVISION:return True
  if v.get('audio_schema')!=1:return now-int(v.get('checked',0))>=12*3600
  if qobuz_enabled() and not v.get('digital_audio') and now-int(v.get('checked',0))>=12*3600:return True
  incomplete=not all(v.get('fields',{}).get(k) or a.get(k) for k in ('label','duration','track_count')) or not v.get('profiles') or any(not p.get('bio') or not any(p.get(k) for k in SOCIAL.values()) for p in v.get('profiles',[])) or not v.get('listenbrainz')
  return now-int(v.get('checked',0))>=(12*3600 if incomplete or v.get('errors') else 24*3600 if priority.get(a['id'],(5,999))[0]<=1 else 14*86400)
 def order(a):
  v=out.get(a['id'],{});rank,age=priority.get(a['id'],(5,999));unvisited=v.get('refresh_revision')!=REFRESH_REVISION
  # Today and tomorrow, then upcoming reserved days, then every unvisited entry.
  # Past incomplete albums must not starve the genre pool or the rest of the catalog.
  tier=0 if rank<=1 else 1 if rank==3 else 2 if unvisited else 3
  essential_missing=not all(v.get('fields',{}).get(k) or a.get(k) for k in ('label','duration','track_count'))
  direct=essential_missing and any(hints(a,{'group':v.get('group')}))
  return (tier,0 if direct else 1,0 if unvisited else 1,rank if tier<2 else 0,int(v.get('checked',0)),age,a['id'])
 eligible=sorted((a for a in catalog if (a['id'] in target_ids if target_ids is not None else due(a)) and (seen is None or a['id'] not in seen)),key=order)
 attempted=0
 if apple_client is not None:
  import field_metadata
  preview=load(site/'data/preview-index.json',{})
  for a in eligible[:budget]:
   id=a['id'];r=out.setdefault(id,{'identity':identities[id]});r.setdefault('fields',{});r.setdefault('profiles',[])
   hints_a={**a,**seed_for(a,seeds).get('fields',{})}
   v=preview.get(id,{})
   if normal(v.get('artist'))==normal(a.get('artist')) and normal(v.get('album'))==normal(a.get('title')) and url_ok(v.get('store'),{'music.apple.com','itunes.apple.com'}):hints_a['apple_source']=v['store']
   status=field_metadata.fill(hints_a,r,apple_client,now);apple_client.outcomes[status]+=1
   r['apple_status']=status
   save(cache,out)
  c.deadline=time.monotonic()+390
 for a in eligible[:budget]:
  if getattr(c,'deadline',float('inf'))<time.monotonic() or sum(getattr(c,'stats',{}).values())>=250:break
  id=a['id'];attempted+=1
  if seen is not None:seen.add(id)
  try:r=enrich(c,a,seed_for(a,seeds),out.get(id,{}),**({'apple_client':apple_client,'now':now,'apple_prepared':True} if apple_client is not None else {}))
  except Exception as e:
   r={**out.get(id,{}),'errors':['invalid provider response: '+type(e).__name__]};r.setdefault('fields',{});r.setdefault('profiles',[])
  r['checked']=now;r['identity']=identities[id];r['refresh_revision']=REFRESH_REVISION;r['audio_schema']=1 if r.get('fields',{}).get('release_formats') or not r.get('errors') else 0;out[id]=r
  print('Core metadata:',id,a.get('artist'),a.get('title'),json.dumps({'fields':sorted(r['fields']),'profiles':len(r['profiles']),'socials':sum(any(p.get(k) for k in SOCIAL.values()) for p in r['profiles']),'bio':sum(bool(p.get('bio')) for p in r['profiles']),'lb_tags':len(r.get('listenbrainz',{}).get('tags',[])),'digital_audio':{k:v for k,v in (r.get('digital_audio') or {}).items() if k in ('bits','khz','edition')},'release_formats':r.get('fields',{}).get('release_formats'),'cd_reference':bool(r.get('cd_source')),'errors':r.get('errors',[])},ensure_ascii=False),flush=True)
  save(cache,out) # checkpoint after every album
 # Keep the cache intact across runs and publish the non-sensitive readiness flag.
 save(cache,out);by_id={a['id']:a for a in catalog};public={k:{**{f:v for f,v in r.items() if f not in ('errors','checked','identity','audio_schema','refresh_revision','apple_retry_after','apple_status')},'selection_ready':selection_ready(by_id[k],r)} for k,r in out.items() if r.get('fields') or r.get('profiles') or r.get('listenbrainz')};save(site/'core-metadata/index.json',public)
 refreshed=sum(v.get('refresh_revision')==REFRESH_REVISION for v in out.values());ready=sum(bool(v.get('selection_ready')) for v in public.values());report={'total':len(catalog),'reviewed':refreshed,'pending':len(catalog)-refreshed,'ready':ready,'attempted_this_run':attempted,'blocked_sources':sorted(getattr(c,'blocked',set())),'reviewed_with_errors':sum(v.get('refresh_revision')==REFRESH_REVISION and bool(v.get('errors')) for v in out.values()),'reviewed_without_match':sum(v.get('refresh_revision')==REFRESH_REVISION and not valid_id(v.get('group')) for v in out.values()),'provider_failures':dict(getattr(c,'errors',{})),'provider_requests':dict(getattr(c,'stats',{})),'block_reasons':dict(getattr(c,'block_reasons',{}))}
 save(cache.with_name('core-refresh-health.json'),report)
 print('Catalog refresh health:',json.dumps(report),flush=True)
 if summarize:write_summary(report)
 print('Core metadata health:',json.dumps({'catalog':len(catalog),'indexed':len(out),'requests':dict(getattr(c,'stats',{})),'failures':dict(getattr(c,'errors',{})),'qobuz_authorized':qobuz_enabled(),'with_digital_audio':sum(bool(r.get('digital_audio')) for r in out.values()),'with_release_formats':sum(bool(r.get('fields',{}).get('release_formats')) for r in out.values()),'with_cd_reference':sum(bool(r.get('cd_source')) for r in out.values()),'with_duration':sum(bool(r.get('fields',{}).get('duration')) for r in out.values()),'with_label':sum(bool(r.get('fields',{}).get('label')) for r in out.values()),'with_bio':sum(any(p.get('bio') for p in r.get('profiles',[])) for r in out.values()),'with_listenbrainz':sum(bool(r.get('listenbrainz')) for r in out.values())}),flush=True);return public
def write_summary(report):
 if not os.getenv('GITHUB_STEP_SUMMARY'):return
 with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
  f.write('\n## Revisão de metadados (catálogo comum)\n\n')
  f.write(f"- Revistos/tentados: {report['reviewed']}/{report['total']}; pendentes de primeira tentativa: {report['pending']}\n- Tentativas nesta execução: {report['attempted_this_run']}\n- Fichas com metadados essenciais e biografia: {report['ready']}\n- Revistos com erros de fontes (nova tentativa após intervalo): {report['reviewed_with_errors']}\n- Revistos sem identificação MusicBrainz confirmada: {report['reviewed_without_match']}\n")
  if report.get('stop_reason'):f.write('- Motivo de término: '+report['stop_reason']+'\n')
  f.write('- Pedidos por fornecedor: '+str(report['provider_requests'])+'\n- Falhas HTTP/rede: '+str(report['provider_failures'])+'\n- Fontes suspensas: '+str(report['block_reasons'])+'\n')

def review_batches(site,cache,budget,batches,restart_refresh=False,client=None):
 # A single client per workflow: share resolved requests and respect provider suspension across batches.
 c=client or Client();seen=set();requests=Counter();failures=Counter();report={}
 for i in range(batches):
  print(f'Lote {i+1}/{batches}',flush=True)
  c.deadline=time.monotonic()+390;c.stats=Counter();c.errors=Counter()
  build(site,cache,budget,c,restart_refresh=restart_refresh and i==0,seen=seen,summarize=False)
  report=load(cache.with_name('core-refresh-health.json'),{})
  requests.update(c.stats);failures.update(c.errors)
  if not report['attempted_this_run']:
   reason='Sem mais álbuns elegíveis nesta execução (inclui intervalo para novas tentativas)';break
 else:reason='Limite de lotes atingido'
 report.update(attempted_this_run=len(seen),provider_requests=dict(requests),provider_failures=dict(failures),stop_reason=reason)
 save(cache.with_name('core-refresh-health.json'),report);write_summary(report)
 print('Catalog review final:',json.dumps(report,ensure_ascii=False),flush=True)
 return report

class OfflineClient:
 def mb(self,*a,**k):raise RuntimeError('not queried')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--budget',type=int,default=18);p.add_argument('--restart-refresh',action='store_true');p.add_argument('--batches',type=int);a=p.parse_args()
 if a.batches is not None and not 1<=a.batches<=8:p.error('--batches must be 1–8')
 site=BASE/'site';cache=BASE/'.needle-cache/core-metadata.json';budget=min(40,max(0,a.budget))
 if a.batches is not None:review_batches(site,cache,budget,a.batches,a.restart_refresh)
 else:build(site,cache,budget,restart_refresh=a.restart_refresh)
