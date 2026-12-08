"""Editorial discovery, persistent queues, strict type checks. No paid API."""
import calendar, datetime as dt, json, os, re, time, unicodedata, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from classics import SOURCES
from html.parser import HTMLParser

SEED=Path(__file__).with_name('discovery_seed.json')
TARGET_CLASSIC=3000
TARGET_RECENT=500
RECENT_SERIES={'9e28cd79-7a4c-4f19-ac8c-7818568c4c1f':'Pitchfork · Best New Album'}
EXTRA_SERIES={
 '3dc7bd2d-959b-4f46-a767-2c6b3b61e81e':'Rolling Stone · Best Albums of 2025',
 '4e8e28ce-035c-4d47-91cd-a3697d1d90a7':'Rolling Stone · Best Albums of the Eighties',
 'a3fc624a-9120-446f-9e8b-254c763bcf0a':'Metal Hammer · Best Albums of 2022',
 'ffa58376-ef75-417d-898e-35b08dbf64dd':'Metal Hammer · Best Albums of 2023',
}
FEEDS={'Pitchfork · Best New Albums':'https://pitchfork.com/feed/reviews/best/albums/rss','Stereogum · Album of the Week':'https://stereogum.com/category/reviews/album-of-the-week/feed'}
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

class SourceClient:
 """One MB request per 1.25s; retry with Retry-After; stop a failing host for this run."""
 def __init__(self):self.last=0;self.blocked=set();self.requests=Counter()
 def fetch(self,url):
  host=urllib.parse.urlparse(url).hostname or '';is_mb=host=='musicbrainz.org'
  if host in self.blocked:raise RuntimeError('circuit open: '+host)
  for attempt in range(3):
   if is_mb:time.sleep(max(0,1.25-(time.monotonic()-self.last)))
   self.requests[host]+=1
   try:
    self.last=time.monotonic() if is_mb else self.last
    req=urllib.request.Request(url,headers={'User-Agent':'needle-daily/0.3.0 (non-commercial music discovery; https://github.com/'+os.getenv('GITHUB_REPOSITORY','')+')','Accept':'application/json, application/xml, text/xml, text/html, */*'})
    with urllib.request.urlopen(req,timeout=12) as res:
     data=res.read(16*1024*1024+1)
     if len(data)>16*1024*1024:raise ValueError('response too large')
     return data
   except urllib.error.HTTPError as e:
    if e.code not in (429,500,502,503,504):raise
    wait=e.headers.get('Retry-After','') if e.headers else ''
    delay=max(3*2**attempt,int(wait) if wait.isdigit() else 0)
    print(f'HTTP {e.code} {host}; retry {attempt+1}/3',flush=True)
    if attempt==2 or delay>60:self.blocked.add(host);raise
    time.sleep(delay)
   except (urllib.error.URLError,TimeoutError) as e:
    if attempt==2:self.blocked.add(host);raise
    time.sleep(3*2**attempt)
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

def parse_feed(raw,label):
 root=ET.fromstring(raw);out=[]
 for item in list(root.findall('.//item'))+list(root.findall('.//{*}entry')):
  title=(item.findtext('title') or item.findtext('{*}title') or '').strip();link=item.findtext('link') or item.findtext('{*}link') or ''
  if not link:
   el=item.find('{*}link');link=el.get('href','') if el is not None else ''
  u=urllib.parse.urlparse(link);host=(u.hostname or '').removeprefix('www.')
  if u.scheme!='https' or host not in ('pitchfork.com','stereogum.com'):continue
  title=re.sub(r'^Album of the Week\s*[:–—-]\s*','',title,flags=re.I);title=re.sub(r'\s*(?:Album Review|\| Pitchfork|\| Stereogum)\s*$','',title,flags=re.I);title=re.sub(r'\s+Album Review$','',title,flags=re.I)
  if host=='pitchfork.com' and not u.path.startswith('/reviews/'):continue
  parts=re.split(r':\s+|\s+[–—-]\s+',title,maxsplit=1)
  if len(parts)!=2:continue
  artist,name=(s.strip(' \"“”‘’') for s in parts)
  if artist and name:out.append(dict(artist=artist,title=name,source=label,source_url=link))
 return out

def query_group(client,a):
 q='releasegroup:"'+a['title'].replace('"','')+'" AND artist:"'+a['artist'].replace('"','')+'"'
 for g in client.mb('release-group',{'query':q,'limit':15}).get('release-groups',[]):
  if norm(g.get('title',''))==norm(a['title']) and norm(artist_credit(g))==norm(a['artist']) and g.get('primary-type')=='Album' and set(g.get('secondary-types') or [])<={'Live'}:return g
 return None

def collect(catalog,day,client,state,report,save,budget=180):
 """Import distinct candidates in batches, retaining source index and retry queues."""
 deadline=time.monotonic()+900
 sources=state.setdefault('sources',{});done=set(state.setdefault('done',[]));pending=state.setdefault('pending_feed',{});rejected=state.setdefault('rejected',{});genre_cache=state.setdefault('artist_genres',{});deferred=state.setdefault('deferred',{})
 def event(label,status,**kw):
  report['sources'].append(dict(source=label,status=status,**kw));print(label,status,kw,flush=True)
 def persist():state['done']=sorted(done);save(state)
 known_ids={a.get('mbid') for a in catalog if a.get('mbid')};known_keys={key(a) for a in catalog}
 # Fetch independent editorial feeds before MB queries; store unmatched rows for retries.
 for label,url in FEEDS.items():
  try:
   candidates=parse_feed(client.fetch(url),label)
   for a in candidates:
    if key(a) not in known_keys:pending[key(a)]=a
   event(label,'ok' if candidates else 'empty_or_unparsed',candidates=len(candidates))
  except Exception as e:event(label,'error',error=str(e))
 persist()
 # Index recent source first; rotate historical sources, reusing cached IDs on failure.
 all_sources={**RECENT_SERIES,**SOURCES,**EXTRA_SERIES}
 ordered=sorted(all_sources,key=lambda sid:(sid not in RECENT_SERIES,sources.get(sid,{}).get('checked',''),sid))
 for sid in ordered:
  row=sources.get(sid,{})
  ttl=2 if sid in RECENT_SERIES else 30
  if row.get('checked','')>(day-dt.timedelta(days=ttl)).isoformat() and row.get('ids'):continue
  if 'musicbrainz.org' in client.blocked or time.monotonic()>deadline:break
  try:
   doc=client.mb('series/'+sid,{'inc':'release-group-rels'});method='json'
   try:found=series_ids(doc)
   except ValueError:found={}
   if not found:found,method=alternate_series(client,sid)
   if not found:raise ValueError('empty release-group relationships in JSON/XML/table')
   old_ids=set(row.get('ids',[]))
   sources[sid]={'checked':day.isoformat(),'ids':sorted(set(found)|old_ids),'numbers':{**row.get('numbers',{}),**{gid:r['number'] for gid,r in found.items() if r['number']}}}
   event(all_sources[sid],'ok',candidates=len(found),method=method);persist()
  except Exception as e:event(all_sources[sid],'error',error=str(e),cached=len(row.get('ids',[])))
 # Membership order: recent sources first; do not mark temporary failures done.
 members={}
 for sid,label in all_sources.items():
  for gid in sources.get(sid,{}).get('ids',[]):
   if UUID.fullmatch(gid):members.setdefault(gid,sid)
 # Prioritize feed candidates and current review dates in the Pitchfork series.
 for k,a in sorted(pending.items(),key=lambda x:x[1].get('last_attempt',''))[:40]:
  if k in known_keys:pending.pop(k,None);continue
  if 'musicbrainz.org' in client.blocked or time.monotonic()>deadline:break
  try:
   a['last_attempt']=day.isoformat();g=query_group(client,a)
   if not g:event(a['source'],'unmatched',artist=a['artist'],title=a['title']);continue
   d=client.mb('release-group/'+g['id'],{'inc':'artist-credits+genres'});row=from_group(d,a['source'],a['source_url'],day)
   if row:
    report['added_online']+=add(catalog,row);known_ids.add(g['id']);known_keys.add(key(row));pending.pop(k,None)
   else:event(a['source'],'ineligible_or_missing_date',artist=a['artist'],title=a['title'])
  except Exception as e:event(a['source'],'candidate_retry',error=str(e))
 persist()
 def priority(gid):
  sid=members[gid];num=sources[sid].get('numbers',{}).get(gid,'');return (sid not in RECENT_SERIES, ''.join(chr(127-ord(c)) if ord(c)<127 else c for c in num),gid)
 candidates=sorted((gid for gid in set(members)-done-known_ids if deferred.get(gid,'')<=day.isoformat()),key=priority)
 vocab=set(state.get('genre_vocabulary',[]))
 if candidates and 'musicbrainz.org' not in client.blocked and (not vocab or state.get('genre_vocabulary_checked','')<(day-dt.timedelta(days=90)).isoformat()):
  try:
   raw=client.fetch('https://musicbrainz.org/ws/2/genre/all?fmt=txt').decode('utf-8')
   names=[norm(x) for x in raw.splitlines() if x.strip()]
   if len(names)<100 or '<html' in raw.lower():raise ValueError('invalid official genre vocabulary')
   vocab=set(names);state['genre_vocabulary']=sorted(vocab);state['genre_vocabulary_checked']=day.isoformat();persist()
  except Exception as e:event('MusicBrainz · genre vocabulary','error',error=str(e))
 # Batch indexed searches retrieve up to 35 albums per request. Fetch only exact matching IDs.
 for start in range(0,min(len(candidates),budget),35):
  if 'musicbrainz.org' in client.blocked or time.monotonic()>deadline:break
  ids=candidates[start:min(start+35,budget)];batch={}
  try:
   doc=client.mb('release-group',{'query':' OR '.join('rgid:'+gid for gid in ids),'limit':len(ids)})
   batch={g['id']:g for g in doc.get('release-groups',[]) if g.get('id') in ids}
   if not batch:event('MusicBrainz · batch','empty',requested=len(ids))
  except Exception as e:event('MusicBrainz · batch','error',error=str(e))
  for gid in ids:
   if 'musicbrainz.org' in client.blocked or time.monotonic()>deadline:break
   sid=members[gid];g=batch.get(gid)
   try:
    # Avoid rich lookups for known ineligible types.
    if g and g.get('primary-type') and (g['primary-type']!='Album' or not set(g.get('secondary-types') or [])<={'Live'}):
     done.add(gid);rejected[gid]='type';continue
    # Full lookups provide explicit genre classification. Limit network usage per run.
    if g and not g.get('genres') and vocab:g['genres']=official_genres(g,vocab)
    if not g or not g.get('genres'):
     try:g=client.mb('release-group/'+gid,{'inc':'artist-credits+genres'})
     except Exception as e:
      if not g:raise
      event(all_sources[sid],'metadata_deferred',id=gid,error=str(e))
    a=from_group(g,all_sources[sid],'https://musicbrainz.org/series/'+sid,day)
    if not a:
     types=set(g.get('secondary-types') or [])
     if g.get('primary-type') and (g['primary-type']!='Album' or not types<={'Live'}):done.add(gid);rejected[gid]='type'
     else:
      deferred[gid]=(day+dt.timedelta(days=14)).isoformat();event(all_sources[sid],'candidate_retry',id=gid,reason='missing or uncertain date/identity')
     continue
    if not a['genre']:
     # Artist genres only as explicitly attributed fallback, not invented album tags.
     credits=g.get('artist-credit') or [];aid=(credits[0].get('artist') or {}).get('id') if credits else None
     if aid and UUID.fullmatch(aid):
      if aid not in genre_cache:
       try:
        ar=client.mb('artist/'+aid,{'inc':'genres'});genre_cache[aid]=', '.join([x['name'] for x in sorted(ar.get('genres') or [],key=lambda x:-x.get('count',0)) if x.get('name') and x.get('count',1)>0][:3])
       except Exception as e:event(all_sources[sid],'genre_deferred',id=gid,error=str(e))
      if genre_cache.get(aid):a['genre']=genre_cache[aid];a['genre_source']='MusicBrainz · géneros do artista (aproximação)'
    else:a['genre_source']='MusicBrainz · géneros do álbum'
    report['added_online']+=add(catalog,a);known_ids.add(gid);done.add(gid);deferred.pop(gid,None)
   except Exception as e:
    deferred[gid]=(day+dt.timedelta(days=1)).isoformat();event(all_sources[sid],'candidate_retry',id=gid,error=str(e))
  persist()
 report['indexed']=len(members);report['pending_index']=len(set(members)-done-known_ids);report['pending_feed']=len(pending);persist()
