"""Discover disc artwork. No image bytes are persisted; public display needs permission.
API keys never leave the runner. Discogs responses are not stored in the persistent cache.
"""
import argparse, datetime as dt, io, json, os, re, time, unicodedata
from pathlib import Path
from urllib.parse import urlparse, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from PIL import Image
from zoneinfo import ZoneInfo

ORDER=('fanart','discogs','caa')
UUID=re.compile(r'^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$',re.I)
UA='needle/0.3.7 (public music discovery; https://github.com/)'
SOURCES={'fanart':'Fanart.tv','discogs':'Discogs','caa':'Cover Art Archive'}
HOSTS={'fanart':('fanart.tv',),'discogs':('discogs.com','discogsusercontent.com'),'caa':('coverartarchive.org','archive.org')}
ROOT=Path(__file__).resolve().parents[1]

def url_ok(url,provider):
    try:
        u=urlparse(url);host=u.hostname or ''
        return u.scheme=='https' and not u.username and not u.password and any(host==d or host.endswith('.'+d) for d in HOSTS[provider])
    except (ValueError,TypeError):return False

def https(url):return re.sub(r'^http://','https://',str(url or ''))
def normal(s):return ''.join(c for c in unicodedata.normalize('NFKD',str(s)).casefold() if c.isalnum() and not unicodedata.combining(c))
def number(v):
    try:return int(v)
    except (TypeError,ValueError):return 0

def disk_png(raw):
    """Conservative: square, alpha cutout, centred circular footprint; reject covers/labels on opaque backgrounds."""
    try:
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ('PNG','WEBP') or min(im.size)<350 or max(im.size)>4096 or not .94<=im.width/im.height<=1.06:return False
            alpha=im.convert('RGBA').getchannel('A').resize((100,100));px=alpha.load()
            outside=[px[x,y] for x,y in ((3,3),(96,3),(3,96),(96,96),(10,10),(89,10),(10,89),(89,89))]
            ring=[px[x,y] for x,y in ((50,8),(50,91),(8,50),(91,50),(22,22),(77,22),(22,77),(77,77))]
            return max(outside)<=30 and sum(v>=30 for v in ring)>=7
    except (OSError,ValueError,Image.DecompressionBombError):return False

def fanart_candidates(doc,gid):
    # v3.2 album endpoint + legacy dictionary and artist endpoint forms.
    if not isinstance(doc,dict):return []
    if isinstance(doc.get('data'),dict):doc=doc['data']
    albums=doc.get('albums')
    if isinstance(albums,dict):doc=albums.get(gid,{})
    elif isinstance(albums,list):doc=next((x for x in albums if x.get('release_group_id')==gid),{})
    elif gid in doc and isinstance(doc[gid],dict):doc=doc[gid]
    if doc.get('release_group_id') and doc['release_group_id']!=gid:return []
    found=[]
    for i in doc.get('cdart') or []:
        if str(i.get('disc_type','')).strip().lower() not in ('vinyl','vinyl record','lp'):continue
        if str(i.get('disc','1')) not in ('1','01',''):continue
        u=https(i.get('url'))
        if not url_ok(u,'fanart'):continue
        found.append({'provider':'fanart','url':u,'source':u, 'description':'Vinil · imagem da comunidade','likes':number(i.get('likes')),'image_id':str(i.get('id',''))})
    return sorted(found,key=lambda r:(-r['likes'],r['image_id']))

def vinyl_media(rel):
    media=rel.get('media') or []
    return rel.get('status')=='Official' and bool(media) and all('vinyl' in str(m.get('format','')).lower() for m in media)

def caa_candidates(doc,rid):
    out=[]
    for im in doc.get('images') or []:
        if im.get('approved') is not True or 'Medium' not in im.get('types',[]) or im.get('front') or im.get('back'):continue
        # Explicit disc 2 or later excluded; opaque/ambiguous scans require review.
        comment=str(im.get('comment',''))
        if re.search(r'\b(?:disc|disk|record|vinyl|lp|side)\s*(?:[2-9]|[B-D])\b',comment,re.I):continue
        u=https(im.get('image'))
        if url_ok(u,'caa'):out.append({'provider':'caa','url':u,'source':'https://musicbrainz.org/release/'+rid,'description':'Vinil · edição MusicBrainz / CAA','image_id':str(im.get('id','')),'medium_comment':comment})
    return out

def discogs_match(rel,a):
    formats=rel.get('formats') or []
    return bool(formats) and all(str(f.get('name','')).lower()=='vinyl' for f in formats) and normal(rel.get('title'))==normal(a.get('title')) and normal(' '.join(str(x.get('anv') or x.get('name','')) for x in rel.get('artists',[])))==normal(a.get('artist'))

def discogs_candidates(rel):
    rid=number(rel.get('id'));out=[]
    if not rid:return out
    for im in rel.get('images') or []:
        u=https(im.get('uri'))
        if im.get('type')=='secondary' and url_ok(u,'discogs'):
            out.append({'provider':'discogs','url':u,'source':'https://www.discogs.com/release/'+str(rid),'description':'Vinil · edição Discogs','image_id':u.rsplit('/',1)[-1]})
    return out

class Client:
    def __init__(self):self.blocked=set();self.counts={};self.last={}
    def request(self,url,provider,headers=None,cap=3_000_000):
        if provider in self.blocked:raise RuntimeError('provider deferred')
        if self.counts.get(provider,0)>=60:raise RuntimeError('budget')
        delay=2.2 if provider=='mb' else .5
        time.sleep(max(0,delay-(time.monotonic()-self.last.get(provider,0))))
        self.last[provider]=time.monotonic();self.counts[provider]=self.counts.get(provider,0)+1
        try:
            with urlopen(Request(url,headers={'User-Agent':UA,**(headers or {})}),timeout=10) as res:
                data=res.read(cap+1)
                if len(data)>cap:raise ValueError('response too large')
                return data
        except HTTPError as e:
            if e.code==404:return None
            if e.code in (401,403,429,500,502,503,504):self.blocked.add(provider)
            raise RuntimeError('HTTP '+str(e.code)) from None
        except Exception as e:
            # Never log URLs or headers with authentication material.
            self.blocked.add(provider);raise RuntimeError(type(e).__name__) from None
    def json(self,url,provider,headers=None):
        b=self.request(url,provider,headers);return json.loads(b) if b else {}
    def image(self,r):return self.request(r['url'],r['provider'],cap=12_000_000)

def load(p,default):
    try:return json.loads(p.read_text())
    except (OSError,ValueError):return default

def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(v,ensure_ascii=False,indent=2));tmp.replace(p)

def approved_image(v):return isinstance(v,dict) and v.get('full_disc') is True and isinstance(v.get('permission'),str) and bool(v['permission'].strip())

def select(candidates,client,approved,allowed):
    for r in candidates[:4]:
        permission=approved.get(r['url']);explicit=approved_image(permission)
        # Manual approvals are per exact URL. Provider-level opt-in requires actual rights for the intended use.
        if not explicit and r['provider'] not in allowed:continue
        if explicit:
            return {**r,'credit':str(permission.get('credit') or SOURCES[r['provider']])}
        if r['provider']=='caa' and not re.search(r'\b(?:vinyl|record|lp|disco)\b',r.get('medium_comment',''),re.I):continue
        try:
            if disk_png(client.image(r) or b''):return {**r,'credit':SOURCES[r['provider']]}
        except Exception:continue
    return None

def build(site,cache_path,budget,client=None,env=None,now=None,approved=None):
    client=client or Client();env=os.environ if env is None else env;now=now or dt.datetime.now(dt.timezone.utc);today=now.astimezone(ZoneInfo('Europe/Lisbon')).date()
    approved=approved if approved is not None else load(ROOT/'scripts/vinyl_art_approved.json',{})
    allowed={v.strip() for v in env.get('VINYL_ART_PERMITTED_SOURCES','').lower().split(',')} & set(ORDER)
    # Discogs requires specific permission to publish/reuse photos; opt-in is separate from authentication.
    key=env.get('FANART_API_KEY','');token=env.get('DISCOGS_TOKEN','')
    import hashlib
    config=','.join(sorted(allowed))+f'|fanart:{bool(key)}|discogs:{bool(token)}|'+hashlib.sha256(json.dumps(approved,sort_keys=True).encode()).hexdigest()
    cache=load(cache_path,{});old=cache.get('art',{});checked=cache.get('checked',{}) if cache.get('config')==config else {}
    # No Discogs API image URLs kept in cross-run cache. Drop any item whose permission has been removed.
    art={k:v for k,v in old.items() if v.get('provider') in ('fanart','caa') and url_ok(v.get('url'),v['provider']) and (v['provider'] in allowed or approved_image(approved.get(v['url'])))}
    catalog=load(site/'data/catalog.json',[]);agenda=load(site/'data/agenda.json',{});albums={a['id']:a for a in catalog};art={k:v for k,v in art.items() if k in albums and v.get('mbid')==albums[k].get('mbid')}
    priority=[v.get('id') for d,v in sorted(agenda.items()) if d>=today.isoformat()][:4];rest=sorted(albums,key=lambda k:(checked.get(k,''),k));ids=list(dict.fromkeys(priority+rest));attempted=0;stats={p:0 for p in ORDER};failures={p:0 for p in ORDER}
    for aid in ids:
        if attempted>=budget:break
        a=albums.get(aid);gid=a.get('mbid','') if a else ''
        if not a or not UUID.fullmatch(str(gid)):continue
        if checked.get(aid,'')>(today-dt.timedelta(days=14)).isoformat() and aid not in priority:continue
        if checked.get(aid)==today.isoformat() and art.get(aid,{}).get('provider')=='fanart':continue
        attempted+=1;selected=None;failed=False
        for provider in ORDER:
            try:
                candidates=[]
                if provider=='fanart' and key:
                    doc=client.json('https://webservice.fanart.tv/v3.2/music/albums/'+gid,'fanart',{'api-key':key})
                    candidates=fanart_candidates(doc,gid)
                elif provider=='discogs' and token:
                    headers={'Authorization':'Discogs token='+token}
                    doc=client.json('https://api.discogs.com/database/search?'+urlencode({'type':'release','artist':a['artist'],'release_title':a['title'],'format':'Vinyl','per_page':8}),provider,headers)
                    for row in (doc.get('results') or [])[:3]:
                        rid=number(row.get('id'))
                        if not rid:continue
                        rel=client.json('https://api.discogs.com/releases/'+str(rid),provider,headers)
                        if not discogs_match(rel,a):continue
                        candidates+=discogs_candidates(rel)
                elif provider=='caa':
                    doc=client.json('https://musicbrainz.org/ws/2/release?'+urlencode({'release-group':gid,'inc':'media','fmt':'json','limit':100}),'mb')
                    releases=[r for r in (doc.get('releases') or []) if vinyl_media(r) and UUID.fullmatch(str(r.get('id','')))]
                    releases.sort(key=lambda r:(not bool(re.search(r'color|colour|splatter|marbl|picture disc|transparent',str(r.get('disambiguation','')),re.I)),r.get('date','9999'),r['id']))
                    for rel in releases[:3]:
                        candidates+=caa_candidates(client.json('https://coverartarchive.org/release/'+rel['id'],'caa'),rel['id'])
                stats[provider]+=len(candidates)
                # Explicit approval may be used for a particular opaque image after human inspection.
                selected=select(candidates,client,approved,allowed)
                if selected:
                    selected.pop('medium_comment',None)
                    selected['mbid']=gid
                    if provider=='discogs':selected['expires_at']=(now+dt.timedelta(hours=6)).isoformat()
                    break
            except Exception as e:
                failed=True;failures[provider]+=1;msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'HTTP \d+|provider deferred|budget',str(e)) else type(e).__name__;print('Vinyl art:',provider,aid,msg)
        if selected:
            previous=art.get(aid)
            if not previous or not failed or ORDER.index(selected['provider'])<=ORDER.index(previous['provider']):art[aid]=selected
        elif not failed:art.pop(aid,None)
        if not failed and (not selected or selected['provider']!='discogs'):checked[aid]=today.isoformat()
    # A limited public metadata index, no secrets and no image binaries.
    save(site/'vinyl-art/index.json',{'art':art,'generated':now.isoformat()})
    save(cache_path,{'config':config,'checked':checked,'art':{k:v for k,v in art.items() if v['provider']!='discogs'}})
    print('Vinyl art health:',json.dumps({'attempted':attempted,'candidates':stats,'failures':failures,'available':{p:sum(v['provider']==p for v in art.values()) for p in ORDER},'fanart_configured':bool(key),'discogs_configured':bool(token),'permitted_sources':sorted(allowed),'requests':getattr(client,'counts',{})},ensure_ascii=False));return art

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--budget',type=int,default=6);p.add_argument('--site',type=Path,default=ROOT/'site');p.add_argument('--cache',type=Path,default=ROOT/'.needle-cache/vinyl-art.json');a=p.parse_args();build(a.site,a.cache,max(0,a.budget))
