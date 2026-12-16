"""Independent factual edition lookup. No Apple artwork, audio or copyright text stored.
Album title, artist and original release year must agree; the full track list is
validated before storing only count/duration and the public edition URL.
"""
import json, time, re
from collections import Counter
from urllib.parse import urlencode, urlparse
from urllib.request import Request, build_opener
from urllib.error import HTTPError
from extra_enrichment import normal, NoRedirect, url_ok


def positive(x): return type(x) is int and x > 0

def same(x,y): return bool(normal(x)) and normal(x)==normal(y)

def title_match(a,b):
    # Store suffixes do not change the underlying album title. Do not strip deluxe,
    # expanded, live, anniversary or remastered edition markers.
    return same(re.sub(r'\s*[-–—]\s*(?:LP|Album)\s*$', '', str(a or ''),flags=re.I),
                re.sub(r'\s*[-–—]\s*(?:LP|Album)\s*$', '', str(b or ''),flags=re.I))

class Deferred(RuntimeError):pass

class AppleClient:
    def __init__(self):
        self.stats=Counter();self.errors=Counter();self.last=0;self.blocked=False;self.deadline=time.monotonic()+210
        self.memo={};self.outcomes=Counter()
    def get(self,path,**params):
        url='https://itunes.apple.com/'+path+'?'+urlencode(params)
        if url in self.memo:return self.memo[url]
        if self.blocked or sum(self.stats.values())>=60 or time.monotonic()+12>self.deadline:raise Deferred('Apple deferred')
        time.sleep(max(0,3.2-(time.monotonic()-self.last)))
        self.last=time.monotonic();self.stats[path]+=1
        try:
            with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'needle/0.4.8 (album metadata)','Accept':'application/json'}),timeout=10) as r:
                raw=r.read(6_000_001)
            if len(raw)>6_000_000:raise ValueError('oversize')
            value=json.loads(raw);rows=value.get('results')
            if not isinstance(rows,list):raise ValueError('invalid results')
            self.memo[url]=rows;return rows
        except HTTPError as e:
            self.errors[str(e.code)]+=1
            if e.code in (401,403,429,503):self.blocked=True
            raise RuntimeError('Apple HTTP '+str(e.code)) from None
        except Exception as e:
            self.errors['request']+=1;raise RuntimeError('Apple request failed') from e

def edition_match(a,r):
    y=str(a.get('date',''))[:4]
    return (r.get('wrapperType')=='collection' and r.get('collectionType')=='Album'
            and positive(r.get('collectionId')) and title_match(r.get('collectionName'),a.get('title'))
            and same(r.get('artistName'),a.get('artist')) and y.isdigit()
            and str(r.get('releaseDate',''))[:4]==y and positive(r.get('trackCount')))

def facts(a,r,rows):
    cid=r['collectionId']; count=r['trackCount']
    if not any(isinstance(x,dict) and x.get('collectionId')==cid and edition_match(a,x) and x.get('trackCount')==count for x in rows):return None
    tracks=[x for x in rows if isinstance(x,dict) and x.get('kind')=='song' and x.get('collectionId')==cid]
    if len(tracks)!=count or not all(positive(x.get('discNumber')) and positive(x.get('trackNumber')) and positive(x.get('trackTimeMillis')) and title_match(x.get('collectionName'),a['title']) for x in tracks):return None
    positions={(x['discNumber'],x['trackNumber']) for x in tracks}
    if len(positions)!=count:return None
    for disc in {d for d,n in positions}:
        nums=sorted(n for d,n in positions if d==disc)
        if nums!=list(range(1,len(nums)+1)):return None
    seconds=(sum(x['trackTimeMillis'] for x in tracks)+500)//1000
    duration=f'{seconds//3600}:{seconds//60%60:02}:{seconds%60:02}' if seconds>=3600 else f'{seconds//60}:{seconds%60:02}'
    src=r.get('collectionViewUrl','')
    if not url_ok(src,{'music.apple.com','itunes.apple.com'}) or not re.search(r'/(?:id)?'+str(cid)+r'/?$',urlparse(src).path):return None
    return {'track_count':str(count),'duration':duration,'source':src,'edition_id':cid,'edition_year':str(r['releaseDate'])[:4]}

def lookup(a,c):
    # Reuse an existing documented Apple album link when available.
    for key in ('apple_music','itunes','apple_source','itunes_source'):
        u=a.get(key)
        if not url_ok(u,{'music.apple.com','itunes.apple.com'}):continue
        path=urlparse(u).path
        m=re.search(r'/album/[^/]+/(?:id)?(\d+)/?$',path)
        if not m:continue
        country=path.split('/')[1].upper()
        if country not in ('PT','US','GB'):country='PT'
        rows=c.get('lookup',id=int(m[1]),entity='song',country=country,limit=200)
        for r in rows:
            if isinstance(r,dict) and r.get('collectionId')==int(m[1]) and edition_match(a,r):
                f=facts(a,r,rows)
                if f:return f
    # Try title+artist in PT; then a second storefront only for a valid no-match.
    # Never switch countries to bypass transport errors or rate limits.
    for country,term,attribute in [('PT',a['artist']+' '+a['title'],''),('PT',a['title'],'albumTerm'),('US',a['artist']+' '+a['title'],'')]:
        rows=c.get('search',term=term,media='music',entity='album',country=country,limit=50,**({'attribute':attribute} if attribute else {}))
        candidates={r['collectionId']:r for r in rows if isinstance(r,dict) and edition_match(a,r)}
        expected=str(a.get('track_count') or '')
        if expected.isdigit():candidates={k:r for k,r in candidates.items() if str(r['trackCount'])==expected}
        if not candidates:continue
        # Do not silently choose conflicting editions. Equal counts alone are not
        # proof of equal duration: compare complete track facts of up to 3 editions.
        if len(candidates)>3:return None
        results=[]
        for r in candidates.values():
            result=facts(a,r,c.get('lookup',id=r['collectionId'],entity='song',country=country,limit=200))
            if not result:return None
            results.append(result)
        if len({(x['duration'],x['track_count']) for x in results})!=1:return None
        return results[0]
    return None

def fill(a,entry,client,now):
    fields=entry.setdefault('fields',{});sources=entry.setdefault('sources',{})
    if all(str(fields.get(k) or a.get(k) or '').strip().lower() not in ('','0','—','-','unknown','desconhecido','n/a') for k in ('duration','track_count')):return 'already_complete'
    if entry.get('apple_retry_after',0)>now:return 'deferred'
    try:r=lookup({**a,**fields},client)
    except Deferred:return 'deferred_budget'
    except (RuntimeError, ValueError, TypeError, KeyError, AttributeError):return 'error'
    if not r:
        entry['apple_retry_after']=now+86400;return 'no_verified_match'
    # Atomic pair; reject conflicts with previous verified data and avoid mixing
    # an existing different edition tracklist with Apple-derived numbers.
    for k in ('duration','track_count'):
        existing=fields.get(k) or a.get(k)
        if existing and str(existing)!=r[k]:return 'conflicting_edition'
    if entry.get('tracks') and entry.get('release_source')!=r['source']:return 'conflicting_edition'
    for k in ('duration','track_count'):
        fields[k]=r[k];sources[k]=r['source']
        entry.setdefault('field_provenance',{})[k]={'source':r['source'],'provider':'itunes','checked':now,'edition_id':r['edition_id'],'edition_year':r['edition_year']}
    entry['apple_edition']={k:r[k] for k in ('source','edition_id','edition_year')}
    entry.pop('apple_retry_after',None)
    return 'matched'
