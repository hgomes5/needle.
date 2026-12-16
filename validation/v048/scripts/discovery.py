"""Editorial discovery, persistent queues, strict type checks. No paid API."""
import calendar, datetime as dt, json, os, re, time, unicodedata, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from collections import Counter
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from classics import SOURCES
from html.parser import HTMLParser

SEED=Path(__file__).with_name('discovery_seed.json')
EDITORIAL_QUEUE=Path(__file__).with_name('recent_editorial.json')
TARGET_CLASSIC=3000
TARGET_RECENT=500
RECENT_SERIES={'9e28cd79-7a4c-4f19-ac8c-7818568c4c1f':'Pitchfork · Best New Album'}
# Peer-award nominations are not equivalent to critical acclaim. Do not import them by default.
EXTRA_SERIES={
 '6597a620-0dd8-41cd-9d3e-8834ef1af935':'Qobuz · Top 100 Albums of 2024',
 'ab7bb895-520d-4308-9eaf-6376a91340b7':'Bandcamp · Essential Releases 2025',
 'e9a6e452-f6af-431e-9984-56046b9c2e05':'Pitchfork · 50 Best IDM Albums',
 '256f2672-a51d-4824-a07f-ae79c5840268':'Resident Advisor · Best Electronic Records 2000–25',
 '3dc7bd2d-959b-4f46-a767-2c6b3b61e81e':'Rolling Stone · Best Albums of 2025',
 '4e8e28ce-035c-4d47-91cd-a3697d1d90a7':'Rolling Stone · Best Albums of the Eighties',
 'a3fc624a-9120-446f-9e8b-254c763bcf0a':'Metal Hammer · Best Albums of 2022',
 'ffa58376-ef75-417d-898e-35b08dbf64dd':'Metal Hammer · Best Albums of 2023',
}
FEEDS={'Pitchfork · Best New Albums':'https://pitchfork.com/feed/reviews/best/albums/rss','Stereogum · Album of the Week':'https://stereogum.com/category/reviews/album-of-the-week/feed',
 'Bandcamp Daily · Album of the Day':'https://daily.bandcamp.com/feed',
 'All About Jazz · Críticas ≥4,5/5':'https://www.allaboutjazz.com/rss_reviews.xml'}
UUID=re.compile(r'^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$',re.I)

def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',str(s).casefold()) if c.isalnum() and not unicodedata.combining(c))
def key(a):return norm(a['artist'])+'|'+norm(a['title'])
def cutoff(day):
 m=day.month-6;y=day.year
 if m<=0:m+=12;y-=1
 return dt.date(y,m,min(day.day,calendar.monthrange(y,m)[1]))
def date_bounds(s):
 try:
  if re.fullmatch(r'\d{4}',s):return dt.date(int(s),1,1),dt.date(int(s),12,31)
  if re.fullmatch(r'\d{4}-\d{2}',s):
   y,m=map(int,s.split('-'));return dt.date(y,m,1),dt.date(y,m,calendar.monthrange(y,m)[1])
  d=dt.date.fromisoformat(s);return d,d
 except (ValueError,TypeError):return None

def kind_for(a,day):
 b=date_bounds(a.get('date',''))
 if not b:return None
 lo,hi=b
 if lo>day:return None
 if hi<cutoff(day):return 'classic'
 if lo>=cutoff(day) and hi<=day:return 'recent'
 return None # ambiguous date crossing window boundaries; never guess

def base(a):
 a=dict(a);gid=a.get('mbid');a.setdefault('id',gid);a.setdefault('type','Estúdio');a.setdefault('genre','');a.setdefault('color','#687450')
 if gid:
  a.setdefault('cover',f'https://coverartarchive.org/release-group/{gid}/front-500');a.setdefault('metadata_source','https://musicbrainz.org/release-group/'+gid)
 a.setdefault('comment',f'«{a["title"]}», de {a["artist"]}, integra a seleção {a["source"]}.')
 if a.get('source','').startswith('Grammy ·'):a['recognition_type']='Nomeação por profissionais da indústria (não é classificação da crítica)'
 a.setdefault('comment_auto',True);a.setdefault('comment_mode','Seleção editorial · guia de escuta em preparação')
 return a

def add(catalog,a):
 # Preserve existing IDs and metadata (including previous personal selections).
 for old in catalog:
  if old['id']==a['id'] or (a.get('mbid') and a['mbid']==old.get('mbid')) or key(a)==key(old):
   for k,v in a.items():
    if k not in ('id','date','kind','artist','title') and v and not old.get(k):old[k]=v
   return False
 catalog.append(a);return True

def bootstrap(catalog,day):
 s=json.loads(SEED.read_text());n=0
 for gid,artist,title,date,genre in s['historical']:
  a=base(dict(mbid=gid,artist=artist,title=title,date=date,genre=genre,kind='classic',source=s['historical_source']['name'],source_url=s['historical_source']['url']))
  n+=add(catalog,a)
 for r in s['recent']:
  a=base(r);a['kind']=kind_for(a,day)
  if a['kind']:n+=add(catalog,a)
 return n

class BudgetReached(RuntimeError):pass

class SourceClient:
 """Separate budgets, conservative rate limit, circuit breaker shared across workflow phases."""
 def __init__(self):
  self.last=0;self.blocked=set();self.requests=Counter();self.stage='default';self.stage_requests=Counter();self.limits={};self.failures=Counter();self.retry_streak=Counter();self.mb_collection_block=None
 def stage_limit(self,stage,limit):self.stage=stage;self.limits[stage]=limit
 def fetch(self,url):
  host=(urllib.parse.urlparse(url).hostname or '').removeprefix('www.');is_mb=host=='musicbrainz.org'
  if host in self.blocked:raise RuntimeError('circuit open: '+host)
  for attempt in range(3):
   if is_mb and self.stage_requests[self.stage]>=self.limits.get(self.stage,99999):raise BudgetReached('MusicBrainz request budget: '+self.stage)
   if is_mb:time.sleep(max(0,2.2-(time.monotonic()-self.last)))
   self.requests[host]+=1
   if is_mb:self.stage_requests[self.stage]+=1
   try:
    self.last=time.monotonic() if is_mb else self.last
    repo=os.getenv('GITHUB_REPOSITORY','')
    ua='needle-daily/0.3.1 (non-commercial music discovery'+('; https://github.com/'+repo if repo else '')+')'
    req=urllib.request.Request(url,headers={'User-Agent':ua,'Accept':'application/json, application/xml, text/xml, text/html, */*'})
    with urllib.request.urlopen(req,timeout=15) as res:
     data=res.read(16*1024*1024+1)
     if len(data)>16*1024*1024:raise ValueError('response too large')
     self.retry_streak[host]=0
     return data
   except urllib.error.HTTPError as e:
    if e.code not in (429,500,502,503,504):raise
    self.failures[host]+=1;self.retry_streak[host]+=1
    wait=e.headers.get('Retry-After','') if e.headers else ''
    try:server_delay=int(wait) if wait.isdigit() else max(0,(parsedate_to_datetime(wait)-dt.datetime.now(dt.timezone.utc)).total_seconds()) if wait else 0
    except (ValueError,TypeError):server_delay=0
    delay=max(8*2**attempt,server_delay)
    print(f'HTTP {e.code} {host}; stage={self.stage}; attempt {attempt+1}/3; failures={self.failures[host]}',flush=True)
    if attempt==2 or delay>60 or (is_mb and self.failures[host]>=5):
     self.blocked.add(host)
     if is_mb:
      from core_metadata import mb_route
      self.mb_collection_block={'operation':mb_route(url),'status':e.code,'retry_after':bool(wait),'at':int(time.time())}
     print('Circuit open:',host,flush=True);raise
    time.sleep(delay)
   except (urllib.error.URLError,TimeoutError) as e:
    self.failures[host]+=1;self.retry_streak[host]+=1
    if attempt==2 or (is_mb and self.failures[host]>=5):
     self.blocked.add(host)
     if is_mb:self.mb_collection_block={'operation':'unknown','status':'network','at':int(time.time())}
     raise
    time.sleep(8*2**attempt)
 def mb(self,path,params):
  return json.loads(self.fetch('https://musicbrainz.org/ws/2/'+path+'?'+urllib.parse.urlencode(dict(params,fmt='json'))))


def artist_credit(g):return ''.join(x.get('name',x.get('artist',{}).get('name',''))+x.get('joinphrase','') for x in g.get('artist-credit',[]))
def from_group(g,source,url,day):
 types=set(g.get('secondary-types') or []);gid=g.get('id','');artist=artist_credit(g);title=g.get('title');date=g.get('first-release-date','')
 if not UUID.fullmatch(gid) or not artist or not title or g.get('primary-type')!='Album' or not types<={'Live'}:return None
 kind=kind_for({'date':date},day)
 if not kind:return None
 # search results may carry generic tags; only explicit genre fields or approved genre vocabulary are used.
 genres=[x['name'] for x in sorted(g.get('genres') or [],key=lambda x:-x.get('count',0)) if x.get('name') and x.get('count',1)>0][:3]
 return base(dict(mbid=gid,artist=artist,title=title,date=date,kind=kind,type='Ao vivo' if 'Live' in types else 'Estúdio',genre=', '.join(genres),source=source,source_url=url))

def series_ids(doc):
 if not isinstance(doc,dict) or not isinstance(doc.get('relations'),list):raise ValueError('missing relations array')
 found={}
 for r in doc['relations']:
  g=r.get('release-group') or r.get('release_group') or {}
  gid=g.get('id','')
  if UUID.fullmatch(gid):found[gid]={'number':str((r.get('attribute-values') or {}).get('number','')),'group':g}
 return found

def series_xml(raw):
 root=ET.fromstring(raw);found={}
 for rel in root.findall('.//{*}relation'):
  g=rel.find('{*}release-group')
  if g is None:continue
  gid=g.get('id','')
  if not UUID.fullmatch(gid):continue
  number=''
  for value in rel.findall('.//{*}attribute-value'):
   if value.get('attribute')=='number':number=(value.text or '').strip()
  found[gid]={'number':number,'group':{}}
 return found

def official_genres(g,vocab):
 return [x for x in (g.get('tags') or []) if norm(x.get('name','')) in vocab and x.get('count',1)>0]

class SeriesRows(HTMLParser):
 """Only release-group links inside actual table rows; no navigation/annotation links."""
 def __init__(self):super().__init__(convert_charrefs=True);self.row=False;self.cell=False;self.cells=[];self.gids=[];self.rows={}
 def handle_starttag(self,tag,attrs):
  if tag=='tr':self.row=True;self.cells=[];self.gids=[]
  elif self.row and tag=='td':self.cell=True;self.cells.append('')
  elif self.row and self.cell and tag=='a':
   path=urllib.parse.urlparse(dict(attrs).get('href','')).path
   m=re.fullmatch(r'/release-group/([a-f0-9-]+)',path,re.I)
   if m and UUID.fullmatch(m[1]):self.gids.append(m[1])
 def handle_data(self,data):
  if self.row and self.cell and self.cells:self.cells[-1]+=data
 def handle_endtag(self,tag):
  if tag=='td':self.cell=False
  if tag=='tr' and self.row:
   if self.gids and len(self.cells)>=4:self.rows[self.gids[0]]={'number':self.cells[0].strip(),'group':{}}
   self.row=False;self.cell=False

def alternate_series(client,sid):
 # Only invoked after a successful but unusable JSON response; never bypass rate limiting.
 try:
  raw=client.fetch('https://musicbrainz.org/ws/2/series/'+sid+'?inc=release-group-rels&fmt=xml');found=series_xml(raw)
  if found:return found,'xml'
 except Exception:
  if 'musicbrainz.org' in client.blocked:raise
 found={}
 for page in range(1,16):
  parser=SeriesRows();parser.feed(client.fetch('https://musicbrainz.org/series/'+sid+'?page='+str(page)).decode('utf-8','replace'))
  fresh=set(parser.rows)-set(found)
  if not fresh:break
  found.update(parser.rows)
 return found,'html'

def editorial_parts(title,host,item):
 """Use explicit metadata or recognisable title syntax; never use the reviewer as artist."""
 strip=lambda x:x.strip(' \"“”‘’')
 artist=item.findtext('{*}artist') or item.findtext('{*}artistName')
 album=item.findtext('{*}album') or item.findtext('{*}albumTitle')
 if artist and album:return strip(artist),strip(album)
 # Quoted title handles commas or colons inside the title itself.
 m=re.fullmatch(r'(.+?)(?:,\s*|:\s*|\s+[–—-]\s+|\s+)[“"](.+)[”"]',title)
 if m:return strip(m[1]),strip(m[2])
 if host=='daily.bandcamp.com':
  parts=re.split(r',\s+|:\s+|\s+[–—-]\s+',title,maxsplit=1)
 else:parts=re.split(r':\s+|\s+[–—-]\s+',title,maxsplit=1)
 if len(parts)==2 and all(strip(v) for v in parts):return strip(parts[0]),strip(parts[1])
 return None

def parse_feed(raw,label,stats=None):
 root=ET.fromstring(raw);out=[]
 items=list(root.findall('.//{*}item'))+list(root.findall('.//{*}entry'))
 if stats is not None:stats['entries']=len(items);stats['unparsed']=0;stats['filtered']=0;stats['identified']=0;stats['rating_missing']=0;stats['rating_below_threshold']=0
 for item in items:
  headline=unescape((item.findtext('{*}title') or '').strip());link=item.findtext('{*}link') or ''
  if not link:
   el=item.find('{*}link');link=el.get('href','') if el is not None else ''
  u=urllib.parse.urlparse(link);host=(u.hostname or '').removeprefix('www.')
  if u.scheme!='https' or host not in ('pitchfork.com','stereogum.com','daily.bandcamp.com','allaboutjazz.com'):continue
  if host=='pitchfork.com' and not u.path.startswith('/reviews/'):continue
  if host=='allaboutjazz.com':
   # Public RSS reviews are not necessarily endorsements. Require an explicit high rating.
   rating=item.findtext('{*}rating') or item.findtext('{*}ratingValue') or '';desc=unescape(item.findtext('{*}description') or item.findtext('{*}summary') or '')
   m=re.search(r'(?<![\d.])([0-5](?:[.,]\d)?)\s*(?:/\s*5|out of 5|stars?)\b',rating+' '+re.sub(r'<[^>]+>',' ',desc),re.I)
   try:score=float((m[1] if m else rating).replace(',','.'))
   except (ValueError,TypeError):score=0
   if not 4.5<=score<=5:
    if stats is not None:
     stats['filtered']+=1;stats['rating_below_threshold' if (rating or m) else 'rating_missing']+=1
    continue
  if host=='daily.bandcamp.com' and not u.path.startswith('/album-of-the-day/'):continue
  if host=='stereogum.com' and not re.match(r'^Album of the Week\s*[:–—-]',headline,re.I):continue
  title=re.sub(r'^Album of the (?:Week|Day)\s*[:–—-]\s*','',headline,flags=re.I)
  title=re.sub(r'\s*(?:Album Review|\| Pitchfork|\| Stereogum|\| Bandcamp Daily)\s*$','',title,flags=re.I);title=re.sub(r'\s+Album Review$','',title,flags=re.I).strip()
  if not title:
   if stats is not None:stats['unparsed']+=1
   continue
  parts=editorial_parts(title,host,item)
  row=dict(source=label,source_url=link,headline=title,host=host)
  if parts:row.update(artist=parts[0],title=parts[1])
  else:row.update(title=title,artist='')
  if stats is not None:stats['identified' if row['artist'] else 'unparsed']+=1
  if host=='pitchfork.com' and not row['artist']:row['title_only']=True
  if host=='allaboutjazz.com':row['editorial_rating']=score
  published=item.findtext('{*}pubDate') or item.findtext('{*}published') or item.findtext('{*}updated') or ''
  try:row['published']=(parsedate_to_datetime(published) if ',' in published else dt.datetime.fromisoformat(published.replace('Z','+00:00'))).date().isoformat()
  except (ValueError,TypeError):pass
  out.append(row)
 return out

def resolve_editorial_identity(a,client):
 """Match headline/URL evidence to Apple results. Not sufficient for import/type/date."""
 if a.get('artist'):return a
 slug=norm(urllib.parse.unquote(urllib.parse.urlparse(a['source_url']).path.rstrip('/').split('/')[-1]))
 headline=norm(a.get('headline',a.get('title','')))
 rows=client.get('search',term=a.get('headline') or a['title'],media='music',entity='album',country='PT',limit=30)
 pairs={}
 for v in rows:
  if not isinstance(v,dict) or v.get('collectionType')!='Album':continue
  artist=v.get('artistName');title=v.get('collectionName')
  if not artist or not title:continue
  combined=norm(artist)+norm(title)
  match=combined==headline or (norm(title)==headline and slug in (combined,combined+'albumreview',combined+'review',combined+'album')) or (combined==slug and headline in (norm(title),combined))
  if match:pairs[(norm(artist),norm(title))]=(artist,title)
 if len(pairs)!=1:return a
 artist,title=next(iter(pairs.values()));return {**a,'artist':artist,'title':title,'identity_evidence':'editorial headline/slug + Apple search','title_only':False}

def pending_key(a):
 return key(a) if a.get('artist') and a.get('title') else 'url:'+a['source_url'].split('?')[0].rstrip('/')

def eligible_group(g):return g.get('primary-type')=='Album' and set(g.get('secondary-types') or [])<={'Live'}
def quoted(s):return '"'+str(s).replace('\\',' ').replace('"',' ').replace('\n',' ')+'"'

def query_group(client,a):
 # Feed publishers omit artists or punctuation. Search broadly, then require identity evidence.
 explicit=bool(a.get('artist'));title=a['title'];host=a.get('host','');headline=a.get('headline',title)
 if explicit:q='releasegroup:'+quoted(title)+' AND artist:'+quoted(a['artist'])
 elif a.get('title_only'):q='releasegroup:'+quoted(title)
 else:
  words=re.findall(r'[^\W_]+',headline,flags=re.UNICODE)[:22]
  if len(words)<2:return None
  terms=' OR '.join(quoted(w) for w in words)
  q='releasegroup:('+terms+') AND artist:('+terms+')'
 matches=[]
 for g in client.mb('release-group',{'query':q,'limit':35 if not explicit else 15}).get('release-groups',[]):
  if not eligible_group(g):continue
  ga=norm(artist_credit(g));gt=norm(g.get('title',''));combined=ga+gt
  if not ga or not gt:continue
  if explicit:match=gt==norm(title) and ga==norm(a['artist'])
  elif a.get('title_only'):
   slug=norm(urllib.parse.unquote(urllib.parse.urlparse(a['source_url']).path.rstrip('/').split('/')[-1]))
   match=gt==norm(title) and slug in (combined,combined+'albumreview',combined+'review',combined+'album')
  else:match=combined==norm(headline)
  if match:matches.append(g)
 unique={g['id']:g for g in matches}
 if not unique and explicit and host=='pitchfork.com' and not a.get('_fallback'):
  return query_group(client,{**a,'artist':'','title':headline,'title_only':True,'_fallback':True})
 return next(iter(unique.values())) if len(unique)==1 else None


def wikidata_genres(client,catalog,day,limit=24):
 missing=sorted((a for a in catalog if not a.get('genre') and UUID.fullmatch(a.get('mbid') or '') and a.get('wikidata_genre_attempt')!=day.isoformat()),key=lambda a:(kind_for(a,day)!='recent',a.get('wikidata_genre_attempt',''),a['id']))[:limit]
 if not missing:return 0
 values=' '.join(quoted(a['mbid']) for a in missing)
 query='SELECT DISTINCT ?mbid ?item ?genreLabel WHERE { VALUES ?mbid { '+values+' } ?item wdt:P436 ?mbid; wdt:P136 ?genre. SERVICE wikibase:label { bd:serviceParam wikibase:language "en,pt". } }'
 url='https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':query,'format':'json'})
 for a in missing:a['wikidata_genre_attempt']=day.isoformat()
 rows=json.loads(client.fetch(url))['results']['bindings'];matches={}
 for r in rows:
  gid=r.get('mbid',{}).get('value','');item=r.get('item',{}).get('value','');label=r.get('genreLabel',{}).get('value','')
  if UUID.fullmatch(gid) and re.fullmatch(r'https?://www.wikidata.org/entity/Q[0-9]+',item) and label and not re.fullmatch(r'Q[0-9]+',label):matches.setdefault(gid,{}).setdefault(item,set()).add(label)
 repaired=0
 for a in missing:
  possible=matches.get(a['mbid'],{})
  if len(possible)!=1:continue
  item,labels=next(iter(possible.items()));a['genre']=', '.join(sorted(labels,key=str.casefold)[:3]);a['genre_source']='Wikidata · géneros do álbum';a['genre_source_url']='https://www.wikidata.org/wiki/'+item.rsplit('/',1)[1];repaired+=1
 return repaired

def collect(catalog,day,client,state,report,save,budget=180):
 """Keep the old index and queues; reserve independent request/candidate budgets."""
 deadline=time.monotonic()+900
 sources=state.setdefault('sources',{});done=set(state.setdefault('done',[]));pending=state.setdefault('pending_feed',{});rejected=state.setdefault('rejected',{});genre_cache=state.setdefault('artist_genres',{});deferred=state.setdefault('deferred',{})
 def event(label,status,**kw):
  report['sources'].append(dict(source=label,status=status,**kw));print(label,status,kw,flush=True)
 def persist():state['done']=sorted(done);save(state)
 def stage(name,limit):
  if hasattr(client,'stage_limit'):client.stage_limit(name,limit)
 def stopped():
  return 'musicbrainz.org' in client.blocked or time.monotonic()>deadline or (hasattr(client,'stage_requests') and client.stage_requests[client.stage]>=client.limits.get(client.stage,99999))
 known_ids={a.get('mbid') for a in catalog if a.get('mbid')};known_keys={key(a) for a in catalog}
 initial_ids={a['id'] for a in catalog}
 all_sources={**RECENT_SERIES,**SOURCES,**EXTRA_SERIES}
 # Source selection is independent of the MB circuit. Do not lose previously queued candidates.
 if EDITORIAL_QUEUE.exists():
  rows=json.loads(EDITORIAL_QUEUE.read_text());n=0
  for a in rows:
   k=pending_key(a)
   if k not in known_keys and k not in pending:pending[k]=a;n+=1
  event('Reserva editorial · candidatos recentes','ok',candidates=n)
 for label,url in FEEDS.items():
  try:
   stats={};candidates=parse_feed(client.fetch(url),label,stats)
   for a in candidates:
    k=pending_key(a)
    if k not in known_keys:
     old=pending.get(k,{})
     if old.get('artist') and not a.get('artist'):a={**a,'artist':old['artist'],'title':old['title'],'title_only':False}
     pending[k]={**old,**a}
   event(label,'ok' if candidates else 'empty_or_unparsed',candidates=len(candidates),**stats)
  except Exception as e:event(label,'error',error=str(e))
 persist()
 def refresh(series,max_sources):
  ordered=sorted(series,key=lambda sid:(sid!='9e28cd79-7a4c-4f19-ac8c-7818568c4c1f',sources.get(sid,{}).get('last_attempt',''),sources.get(sid,{}).get('checked',''),sid))
  tried=0
  for sid in ordered:
   row=sources.get(sid,{})
   ttl=3 if sid in RECENT_SERIES else 30
   if row.get('checked','')>(day-dt.timedelta(days=ttl)).isoformat() and row.get('ids'):continue
   if stopped() or tried>=max_sources:break
   tried+=1;row['last_attempt']=day.isoformat();sources[sid]=row
   try:
    doc=client.mb('series/'+sid,{'inc':'release-group-rels'});method='json'
    try:found=series_ids(doc)
    except ValueError:found={}
    if not found:found,method=alternate_series(client,sid)
    if not found:raise ValueError('empty release-group relationships in JSON/XML/table')
    sources[sid]={**row,'checked':day.isoformat(),'ids':sorted(set(found)|set(row.get('ids',[]))),'numbers':{**row.get('numbers',{}),**{gid:r['number'] for gid,r in found.items() if r['number']}}}
    event(all_sources[sid],'ok',candidates=len(found),method=method)
   except Exception as e:event(all_sources[sid],'error',error=str(e),cached=len(row.get('ids',[])))
   persist()
 def memberships():
  members={}
  for sid in all_sources:
   for gid in sources.get(sid,{}).get('ids',[]):
    if UUID.fullmatch(gid):members.setdefault(gid,sid)
  return members
 def import_row(g,source,url,editorial=None):
  a=from_group(g,source,url,day)
  if not a:return False
  if a['genre']:a['genre_source']='MusicBrainz · géneros do álbum'
  elif editorial and editorial.get('genre'):
   a['genre']=editorial['genre'];a['genre_source']=source+' · classificação editorial';a['genre_source_url']=url
  report['added_online']+=add(catalog,a);known_ids.add(g['id']);known_keys.add(key(a));done.add(g['id']);deferred.pop(g['id'],None)
  return True
 stage('recent_feeds',16)
 # Separate bounded identity resolution, including when MusicBrainz is suspended.
 from field_metadata import AppleClient
 apple=AppleClient();apple.deadline=time.monotonic()+70
 for k,a in list(sorted(pending.items(),key=lambda x:(x[1].get('identity_attempt',''),x[0])))[:12]:
  if a.get('artist') or a.get('identity_attempt')==day.isoformat():continue
  a['identity_attempt']=day.isoformat()
  try:
   resolved=resolve_editorial_identity(a,apple)
   if resolved.get('artist'):
    pending[k]=resolved;event(a['source'],'identity_resolved',method='editorial + Apple')
  except Exception as e:
   event(a['source'],'identity_deferred',error=type(e).__name__)
   if apple.blocked:break
 persist()
 # Rotate feeds by least recently attempted, preferring current published dates within a feed.
 queue=sorted(pending.items(),key=lambda x:(x[1].get('last_attempt',''),-int(x[1].get('published','0000-00-00').replace('-','') or 0),x[0]))
 for k,a in queue[:60]:
  if stopped():break
  if a.get('artist') and key(a) in known_keys:pending.pop(k,None);continue
  if a.get('last_attempt','')>=day.isoformat():continue
  # Retain unmatched evidence. Retry older entries less often, but do not discard without a verified date.
  a['last_attempt']=day.isoformat()
  try:
   g=query_group(client,a)
   if not g:event(a['source'],'unmatched',headline=a.get('headline',a.get('title','')));continue
   if not g.get('first-release-date'):
    g=client.mb('release-group/'+g['id'],{'inc':'artist-credits+genres'})
   if not import_row(g,a['source'],a['source_url'],a):event(a['source'],'ineligible_or_missing_date',headline=a.get('headline',a.get('title','')));continue
   pending.pop(k,None)
  except Exception as e:event(a['source'],'candidate_retry',error=str(e))
  persist()
 # Fetch recent series and their newest members before historical indexing, with separate quotas.
 stage('recent_index',8);refresh(RECENT_SERIES,3)
 vocab=set(state.get('genre_vocabulary',[]))
 stage('genre_vocabulary',2)
 if not stopped() and (not vocab or state.get('genre_vocabulary_checked','')<(day-dt.timedelta(days=90)).isoformat()):
  try:
   raw=client.fetch('https://musicbrainz.org/ws/2/genre/all?fmt=txt').decode('utf-8');names=[norm(x) for x in raw.splitlines() if x.strip()]
   if len(names)<100 or '<html' in raw.lower():raise ValueError('invalid official genre vocabulary')
   vocab=set(names);state['genre_vocabulary']=sorted(vocab);state['genre_vocabulary_checked']=day.isoformat();persist()
  except Exception as e:event('MusicBrainz · genre vocabulary','error',error=str(e))
 def priority(gid,members):
  sid=members[gid];num=sources[sid].get('numbers',{}).get(gid,'');return (sid not in RECENT_SERIES,''.join(chr(127-ord(c)) if ord(c)<127 else c for c in num),gid)
 def process_pool(recent,limit):
  members=memberships()
  candidates=sorted((gid for gid in set(members)-done-known_ids if (members[gid] in RECENT_SERIES)==recent and deferred.get(gid,'')<=day.isoformat()),key=lambda g:priority(g,members))[:limit]
  # Get 25 groups at once. A missing genre never forces expensive per-record calls here.
  fallback_left=3
  for start in range(0,len(candidates),25):
   if stopped():break
   ids=candidates[start:start+25];batch={}
   try:
    doc=client.mb('release-group',{'query':' OR '.join('rgid:'+gid for gid in ids),'limit':len(ids)})
    batch={g['id']:g for g in doc.get('release-groups',[]) if g.get('id') in ids}
    if not batch:event('MusicBrainz · batch','empty',requested=len(ids))
   except Exception as e:event('MusicBrainz · batch','error',error=str(e));continue
   for gid in ids:
    sid=members[gid];g=batch.get(gid)
    if not g or not g.get('first-release-date') or not g.get('primary-type'):
     if fallback_left and not stopped():
      fallback_left-=1
      try:g=client.mb('release-group/'+gid,{'inc':'artist-credits+genres'})
      except Exception as e:event(all_sources[sid],'candidate_retry',id=gid,error=str(e))
     if not g:
      deferred[gid]=(day+dt.timedelta(days=1)).isoformat();continue
    if g.get('primary-type') and not eligible_group(g):done.add(gid);rejected[gid]='type';continue
    if not g.get('genres') and vocab:g['genres']=official_genres(g,vocab)
    if not import_row(g,all_sources[sid],'https://musicbrainz.org/series/'+sid):
     # Leave incomplete results eligible for subsequent lookup, not permanently rejected.
     deferred[gid]=(day+dt.timedelta(days=1)).isoformat();event(all_sources[sid],'candidate_retry',id=gid,reason='missing or uncertain date/identity/type')
   persist()
 recent_budget=min(budget, max(0,round(budget*.4)))
 stage('recent_albums',12);process_pool(True,recent_budget)
 # Fix missing genre tags independently, before the historical quota. Keep existing genres intact.
 stage('genre_repair',10);repaired=0
 missing=sorted((a for a in catalog if not a.get('genre') and a.get('mbid')),key=lambda a:(kind_for(a,day)!='recent',a.get('genre_attempt',''),a['id']))
 for a in missing:
  if stopped():break
  if a.get('genre_attempt')==day.isoformat():continue
  a['genre_attempt']=day.isoformat()
  try:
   g=client.mb('release-group/'+a['mbid'],{'inc':'artist-credits+genres'})
   genres=g.get('genres') or official_genres(g,vocab)
   if genres:a['genre_source']='MusicBrainz · géneros do álbum'
   else:
    credits=g.get('artist-credit') or [];aid=(credits[0].get('artist') or {}).get('id') if credits else None
    if aid and UUID.fullmatch(aid):
     if aid not in genre_cache or not genre_cache[aid]:
      ar=client.mb('artist/'+aid,{'inc':'genres'});genre_cache[aid]=', '.join(x['name'] for x in sorted(ar.get('genres') or [],key=lambda x:-x.get('count',0)) if x.get('name') and x.get('count',1)>0)
     if genre_cache.get(aid):a['genre']=', '.join(genre_cache[aid].split(', ')[:3]);a['genre_source']='MusicBrainz · géneros do artista (aproximação)'
   if genres:a['genre']=', '.join(x['name'] for x in sorted(genres,key=lambda x:-x.get('count',0)) if x.get('name') and x.get('count',1)>0);a['genre']=', '.join(a['genre'].split(', ')[:3])
   repaired+=bool(a.get('genre'))
  except Exception as e:event('MusicBrainz · genre repair','candidate_retry',id=a['id'],error=str(e))
  persist()
 try:
  n=wikidata_genres(client,catalog,day);repaired+=n;event('Wikidata · genre repair','ok',candidates=n)
 except Exception as e:event('Wikidata · genre repair','error',error=str(e))
 persist()
 stage('classic_index',12);refresh({**SOURCES,**EXTRA_SERIES},4)
 stage('classic_albums',14);process_pool(False,budget-recent_budget)
 members=memberships();new=[a for a in catalog if a['id'] not in initial_ids];report['added_online_by_kind']=dict(Counter(kind_for(a,day) for a in new));report['genres_repaired']=repaired
 report['indexed']=len(members);report['pending_index']=len(set(members)-done-known_ids);report['pending_feed']=len(pending);report['request_budgets']=getattr(client,'limits',{});report['requests_by_stage']=dict(getattr(client,'stage_requests',{}));report['http_failures']=dict(getattr(client,'failures',{}));report['blocked_hosts']=sorted(client.blocked);persist()
