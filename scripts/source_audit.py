"""Read-only provider audit. No catalogue, cache or site writes. Only aggregate report."""
import os, json, time, re, unicodedata, datetime, xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode, urlparse, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

UUID=re.compile(r'^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$',re.I)
FIXED=[{'artist':'Lex Walton','title':'ULTIMATE LOVE FOREVER','date':'2026-08-26','gid':'9ee2c3f0-cc27-40ed-bb62-40c23732adc0','aid':'b6799f5e-77dc-456a-b456-9177b92b195c','rid':'32601ce6-7cc4-4025-812a-b220be28c5c7','wiki':'Lex Walton'}, {'artist':'Miles Davis','title':'Kind of Blue','date':'1959','gid':'8e8a594f-2175-38c7-a871-abb68ec363e7','wiki':'Miles Davis'}, {'artist':'The Beatles','title':'Abbey Road','date':'1969','gid':'9162580e-5df4-32de-80cc-f45a8d8a9b1d','wiki':'The Beatles'}]

def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',str(s or '')).casefold() if c.isalnum())
def same(x,y):return bool(norm(x)) and norm(x)==norm(y)
def uid(x):return isinstance(x,str) and bool(UUID.fullmatch(x))
def year(a):return str(a.get('date',''))[:4]
def exact(a,title,artist,date):return same(a['title'],title) and same(a['artist'],artist) and str(date or '')[:4]==year(a)
def credit(d):return ''.join((r.get('name') or r.get('artist',{}).get('name',''))+r.get('joinphrase','') for r in d.get('artist-credit',[]))
def fields(**kw):return sorted(k for k,v in kw.items() if v)
def pos(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and x>0

def duration_seconds(s):
 if not isinstance(s,str) or not re.fullmatch(r'\d+:\d{2}(:\d{2})?',s):return 0
 parts=list(map(int,s.split(':')))
 if any(n>=60 for n in parts[1:]):return 0
 return sum(n*60**i for i,n in enumerate(reversed(parts)))

class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  # Only the public CAA endpoint may redirect to its official HTTPS archive.
  h=urlparse(newurl).hostname or ''; src=urlparse(req.full_url).hostname or ''
  if src=='coverartarchive.org' and urlparse(newurl).scheme=='https' and (h=='archive.org' or h.endswith('.archive.org')):
   return Request(newurl,headers={'User-Agent':'needle-source-audit/1.0','Accept':'application/json'})
  return None
class Audit:
 def __init__(self):self.rows=[];self.last={};self.blocked={};self.opener=build_opener(NoRedirect())
 def note(self,p,op,a,status,available=(),detail='',http=None,ms=None):
  row=dict(source=p,operation=op,album=a.get('artist','')+' — '+a.get('title','') if a else '—',status=status,fields=list(available),detail=detail,http=http,ms=ms);self.rows.append(row);return row
 def call(self,p,op,a,url,params=None,headers=None,body=None,kind='json'):
  h=urlparse(url).hostname; label=p+' '+op
  if h in self.blocked:self.note(p,op,a,'deferred',detail=self.blocked[h]);return None,None
  if params:url+='?'+urlencode(params)
  delay=3.4 if h=='itunes.apple.com' else 2.2 if h=='musicbrainz.org' else 1.25
  time.sleep(max(0,delay-(time.monotonic()-self.last.get(h,0))));self.last[h]=time.monotonic();start=time.monotonic()
  contact=os.getenv('GITHUB_SERVER_URL','https://github.com')+'/'+os.getenv('GITHUB_REPOSITORY','needle')
  hd={'User-Agent':'needle-source-audit/1.0 ('+contact+')','Accept':'application/json' if kind=='json' else 'application/rss+xml, application/xml, text/xml, */*',**(headers or {})}
  if body is not None:hd['Content-Type']='application/json'
  try:
   req=Request(url,headers=hd,data=json.dumps(body).encode() if body is not None else None)
   with self.opener.open(req,timeout=12) as res:
    raw=res.read(5_000_001);code=res.status
   if len(raw)>5_000_000:raise ValueError('large_response')
   value=json.loads(raw) if kind=='json' else ET.fromstring(raw)
   row=self.note(p,op,a,'response',http=code,ms=round((time.monotonic()-start)*1000));return value,row
  except HTTPError as e:
   after=e.headers.get('Retry-After','') if e.headers else ''
   # Never retry in this audit; respect cooldown for whole host for remaining probes.
   if e.code in (401,403,429,503) or after:self.blocked[h]='HTTP '+str(e.code)+(' (Retry-After present)' if after else '')
   detail='Retry-After: '+after if re.fullmatch(r'[0-9]{1,8}|[A-Za-z0-9 ,:-]{10,50}',after) else ('Retry-After present' if after else '')
   self.note(p,op,a,'not_found' if e.code==404 else 'redirect' if 300<=e.code<400 else 'http_error',detail=detail,http=e.code,ms=round((time.monotonic()-start)*1000))
  except Exception as e:self.note(p,op,a,'request_or_parse_error',detail=type(e).__name__,ms=round((time.monotonic()-start)*1000))
  return None,None
 def done(self,row,available=(),status=None,detail=''):
  if row:row.update(fields=list(available),status=status or ('matched' if available else 'matched_no_fields'),detail=detail)

def listrows(d,k):return [x for x in (d.get(k) or []) if isinstance(x,dict)] if isinstance(d,dict) and isinstance(d.get(k),list) else []
def select(rows,predicate):return [v for v in rows if predicate(v)]
def pick(rows,row,b):
 if len(rows)!=1:b.done(row,status='ambiguous' if rows else 'no_verified_match',detail=f'{len(rows)} exact candidates');return None
 return rows[0]

def apple(b,a):
 d,r=b.call('iTunes','album search',a,'https://itunes.apple.com/search',dict(term=a['artist']+' '+a['title'],media='music',entity='album',country='PT',limit=30))
 if r is None:return
 rows=select(listrows(d,'results'),lambda v:exact(a,v.get('collectionName'),v.get('artistName'),v.get('releaseDate')) and v.get('collectionType')=='Album')
 # Multiple editions are reported, not silently merged; inspect one deterministically.
 ids={x.get('collectionId'):x for x in rows if isinstance(x.get('collectionId'),int)}
 if not ids:b.done(r,status='no_verified_match');return
 x=sorted(ids.values(),key=lambda v:v['collectionId'])[0];b.done(r,fields(album_id=True,genre=x.get('primaryGenreName'),label_or_copyright=x.get('copyright'),track_count=pos(x.get('trackCount')),cover=x.get('artworkUrl100')),detail=f'{len(ids)} matched editions; one edition tested')
 d,r=b.call('iTunes','edition tracks',a,'https://itunes.apple.com/lookup',dict(id=x['collectionId'],entity='song',country='PT',limit=200))
 if r is None:return
 allrows=listrows(d,'results');tracks=[v for v in allrows if v.get('kind')=='song' and v.get('collectionId')==x['collectionId']]; count=x.get('trackCount');complete=pos(count) and len(tracks)==count and len({(v.get('discNumber'),v.get('trackNumber')) for v in tracks})==len(tracks)
 b.done(r,fields(track_count=complete,duration=complete and all(pos(v.get('trackTimeMillis')) for v in tracks),preview=any(v.get('trackNumber')==1 and v.get('discNumber',1)==1 and v.get('previewUrl') for v in tracks),label_or_copyright=any(v.get('copyright') for v in allrows if v.get('collectionId')==x['collectionId'] and v.get('wrapperType')=='collection')),status=None if tracks else 'no_verified_match',detail=f'{len(tracks)} tracks; expected {count}')

def audiodb(b,a,aid,gid):
 key=os.getenv('THEAUDIODB_API_KEY');p='TheAudioDB'
 if not key:b.note(p,'API',a,'not_configured');return
 root='https://www.theaudiodb.com/api/v1/json/'+quote(key,safe='')+'/'
 d,r=b.call(p,'artist by name',a,root+'search.php',{'s':a['artist']}); rows=select(listrows(d,'artists'),lambda x:same(x.get('strArtist'),a['artist']))
 if r:
  x=pick(rows,r,b)
  if x:b.done(r,fields(artist_id=uid(x.get('strMusicBrainzID')),bio=x.get('strBiographyEN') or x.get('strBiographyPT'),photo=x.get('strArtistThumb'),socials=any(x.get(k) for k in ('strWebsite','strFacebook','strTwitter','strInstagram')),genre=x.get('strGenre')))
 if aid:
  d,r=b.call(p,'artist by MBID',a,root+'artist-mb.php',{'i':aid});x=pick(select(listrows(d,'artists'),lambda x:x.get('strMusicBrainzID')==aid and same(x.get('strArtist'),a['artist'])),r,b) if r else None
  if x:b.done(r,fields(bio=x.get('strBiographyEN') or x.get('strBiographyPT'),photo=x.get('strArtistThumb'),genre=x.get('strGenre')))
 for op,path,params in [('album by name','searchalbum.php',{'s':a['artist'],'a':a['title']})]+([('album by MBID','album-mb.php',{'i':gid})] if gid else []):
  d,r=b.call(p,op,a,root+path,params)
  if not r:continue
  rows=select(listrows(d,'album'),lambda x:exact(a,x.get('strAlbum'),x.get('strArtist'),x.get('intYearReleased')) and (op!='album by MBID' or x.get('strMusicBrainzID')==gid));x=pick(rows,r,b)
  if not x:continue
  b.done(r,fields(album_id=x.get('idAlbum'),release_group_id=uid(x.get('strMusicBrainzID')),label=x.get('strLabel'),genre=x.get('strGenre'),cover=x.get('strAlbumThumb'),description=x.get('strDescriptionEN')))
  if op=='album by name' and str(x.get('idAlbum','')).isdigit():
   t,tr=b.call(p,'tracks by album ID',a,root+'track.php',{'m':x['idAlbum']});tracks=[v for v in listrows(t,'track') if str(v.get('idAlbum'))==str(x['idAlbum']) and v.get('strTrack')];dur=[v.get('intDuration') for v in tracks]
   b.done(tr,fields(track_count_candidate=tracks,duration_candidate=tracks and all(str(v).isdigit() and int(v)>0 for v in dur)),status=None if tracks else 'no_verified_match',detail=f'{len(tracks)} tracks; completeness not independently verified')

def discogs(b,a):
 token=os.getenv('DISCOGS_TOKEN');p='Discogs'
 if not token:b.note(p,'API',a,'not_configured');return
 hd={'Authorization':'Discogs token='+token};d,r=b.call(p,'release search',a,'https://api.discogs.com/database/search',dict(type='release',artist=a['artist'],release_title=a['title'],year=year(a),per_page=5),hd)
 if not r:return
 rows=listrows(d,'results');b.done(r,fields(candidates=rows),status='candidates' if rows else 'no_verified_match',detail=f'{len(rows)} candidates')
 for x in rows[:3]:
  if not str(x.get('id','')).isdigit():continue
  d,r=b.call(p,'edition details',a,'https://api.discogs.com/releases/'+str(x['id']),headers=hd)
  if not r:continue
  name=''.join(re.sub(r'\s+\(\d+\)$','',v.get('anv') or v.get('name',''))+v.get('join','') for v in listrows(d,'artists'))
  if not exact(a,d.get('title'),name,d.get('year')):b.done(r,status='no_verified_match');continue
  tracks=[v for v in listrows(d,'tracklist') if v.get('type_')!='heading'];ok=bool(tracks) and all(v.get('type_')=='track' and v.get('title') and v.get('position') and not v.get('sub_tracks') for v in tracks) and len({v.get('position') for v in tracks})==len(tracks)
  roles=' '.join(v.get('role','').lower() for v in listrows(d,'extraartists') if not v.get('tracks'))
  b.done(r,fields(label=d.get('labels'),track_count=ok,duration=ok and all(duration_seconds(v.get('duration')) for v in tracks),producers='producer' in roles,engineer='engineer' in roles or 'recorded by' in roles,mixing='mixed by' in roles,mastering='mastered by' in roles,studio=any(v.get('entity_type_name')=='Recorded At' for v in listrows(d,'companies')),cover=d.get('images')),detail='temporary data; no values stored');break

def metadata(b,a):
 gid=a.get('gid');aid=a.get('aid');rid=a.get('rid');p='ListenBrainz'
 if uid(gid):
  hd={'Authorization':'Token '+os.environ['LISTENBRAINZ_TOKEN']} if os.getenv('LISTENBRAINZ_TOKEN') else {}
  d,r=b.call(p,'release-group metadata',a,'https://api.listenbrainz.org/1/metadata/release_group/',{'release_group_mbids':gid,'inc':'artist release tag'},hd)
  if r:
   v=d.get(gid,{}) if isinstance(d,dict) else {};g=v.get('release_group') or {};ar=v.get('artist') or {};ars=ar.get('artists') or []
   if exact(a,g.get('name'),ar.get('name'),g.get('date')):
    recovered=bool(len(ars)==1 and same(ars[0].get('name'),a['artist']) and uid(ars[0].get('artist_mbid')))
    if recovered:aid=ars[0]['artist_mbid']
    candidate=(v.get('release') or {}).get('caa_release_mbid') or g.get('caa_release_mbid');rid=rid or (candidate if uid(candidate) else None)
    b.done(r,fields(artist_id=recovered,release_id_hint=uid(candidate),genre=(v.get('tag') or {}).get('release_group'),artist_relations=any(x.get('rels') or x.get('relations') for x in ars)))
   else:b.done(r,status='no_verified_match')
  d,r=b.call(p,'popularity',a,'https://api.listenbrainz.org/1/popularity/release-group',headers=hd,body={'release_group_mbids':[gid]})
  rows=[x for x in d if isinstance(x,dict) and x.get('release_group_mbid')==gid] if isinstance(d,list) else []
  b.done(r,fields(popularity=bool(rows)),status=None if rows else 'no_verified_match')
 else:b.note(p,'release-group metadata',a,'missing_id')
 # Independent provider calls run even when MusicBrainz is suspended.
 for name,fn,args in [('iTunes',apple,()),('Discogs',discogs,()),('TheAudioDB',audiodb,(aid,gid))]:
  try:fn(b,a,*args)
  except Exception as e:b.note(name,'adapter',a,'adapter_error',detail=type(e).__name__)
 if aid and os.getenv('FANART_API_KEY'):
  d,r=b.call('Fanart.tv','artist images',a,'https://webservice.fanart.tv/v3.2/music/'+aid,headers={'api-key':os.environ['FANART_API_KEY']})
  if r:b.done(r,fields(photo=d.get('artistthumb'),album_images=d.get('albums')),status='unverified_identity' if d.get('mbid') and d['mbid']!=aid else None)
 else:b.note('Fanart.tv','artist images',a,'missing_id' if not aid else 'not_configured')
 if a.get('wiki'):
  for lang in ('en','pt'):
   d,r=b.call('Wikipedia','bio '+lang,a,'https://'+lang+'.wikipedia.org/w/api.php',dict(action='query',format='json',formatversion=2,redirects=1,prop='extracts|pageprops|info',exintro=1,explaintext=1,titles=a['wiki']))
   pages=[x for x in listrows((d or {}).get('query',{}),'pages') if not x.get('missing') and 'disambiguation' not in x.get('pageprops',{})] if isinstance(d,dict) else []
   x=pages[0] if len(pages)==1 else {};b.done(r,fields(bio=x.get('extract')),status='candidate' if x.get('extract') else 'no_verified_match',detail='page title only; identity requires cross-check')
   q=x.get('pageprops',{}).get('wikibase_item')
   if lang=='en' and re.fullmatch(r'Q\d+',str(q)):
    w,wr=b.call('Wikidata','entity from Wikipedia',a,'https://www.wikidata.org/w/api.php',dict(action='wbgetentities',ids=q,props='claims|sitelinks',format='json'))
    c=(w or {}).get('entities',{}).get(q,{}).get('claims',{});ids=[z.get('mainsnak',{}).get('datavalue',{}).get('value') for z in c.get('P434',[])];verified=bool(aid and aid in ids)
    b.done(wr,fields(socials=any(c.get(k) for k in ['P2003','P2013','P2002','P2397','P7085']),website=c.get('P856'),photo=c.get('P18'),artist_id=c.get('P434')),status='matched' if verified else 'candidate',detail='MBID cross-check' if verified else 'identity not independently verified')
    if c.get('P18'):
     img=c['P18'][0].get('mainsnak',{}).get('datavalue',{}).get('value')
     if isinstance(img,str):
      cm,cr=b.call('Wikimedia Commons','image licence',a,'https://commons.wikimedia.org/w/api.php',dict(action='query',format='json',formatversion=2,titles='File:'+img,prop='imageinfo',iiprop='url|extmetadata'))
      pages=listrows((cm or {}).get('query',{}),'pages');info=pages[0].get('imageinfo',[]) if pages else [];ex=info[0].get('extmetadata',{}) if info else {};b.done(cr,fields(photo=bool(info),licence=ex.get('LicenseShortName'),author=ex.get('Artist')),status='candidate' if info else 'no_verified_match')
 if uid(gid):
  # CAA may redirect to its archive; the redirect handler forwards no credentials.
  d,r=b.call('Cover Art Archive','release-group images',a,'https://coverartarchive.org/release-group/'+gid)
  if r:b.done(r,fields(cover=any(x.get('front') for x in listrows(d,'images')),images=listrows(d,'images')))
 if os.getenv('QOBUZ_APP_ID') and os.getenv('QOBUZ_METADATA_AUTHORIZED','').lower()=='true':
  d,r=b.call('Qobuz','authorized album search',a,'https://www.qobuz.com/api.json/0.2/album/search',dict(query=a['artist']+' '+a['title'],limit=25),{'X-App-Id':os.environ['QOBUZ_APP_ID']});rows=select(listrows((d or {}).get('albums',{}),'items'),lambda x:exact(a,x.get('title'),(x.get('artist') or {}).get('name'),x.get('release_date_original') or x.get('release_date_stream')));x=pick(rows,r,b) if r else None
  if x:b.done(r,fields(digital_audio=pos(x.get('maximum_bit_depth')) and pos(x.get('maximum_sampling_rate')),track_count=pos(x.get('tracks_count')),duration=pos(x.get('duration')),label=x.get('label')),detail='edition resolution; verify before use')
 else:b.note('Qobuz','API',a,'not_authorized_or_configured')
 if os.getenv('JAMENDO_CLIENT_ID'):
  d,r=b.call('Jamendo','album tracks',a,'https://api.jamendo.com/v3.0/albums/tracks/',dict(client_id=os.environ['JAMENDO_CLIENT_ID'],format='json',artist_name=a['artist'],limit=50,type='album',audioformat='mp31'))
  rows=select(listrows(d,'results'),lambda x:exact(a,x.get('name'),x.get('artist_name'),x.get('releasedate')));x=pick(rows,r,b) if r else None
  if x:b.done(r,fields(track_count_candidate=x.get('tracks'),preview_candidate=any(t.get('audio') for t in x.get('tracks',[]))),detail='licence not yet verified')
 else:b.note('Jamendo','API',a,'not_configured')
 if os.getenv('LASTFM_API_KEY') and 'lastfm' in [x.strip() for x in os.getenv('EXTRA_ENRICHMENT_PERMITTED_SOURCES','').lower().split(',')]:
  d,r=b.call('Last.fm','album info',a,'https://ws.audioscrobbler.com/2.0/',dict(method='album.getinfo',api_key=os.environ['LASTFM_API_KEY'],format='json',artist=a['artist'],album=a['title'],autocorrect=0));v=(d or {}).get('album',{});b.done(r,fields(tags=v.get('tags'),tracks=v.get('tracks')),status='candidate' if same(v.get('name'),a['title']) and same(v.get('artist'),a['artist']) else 'no_verified_match')
 else:b.note('Last.fm','API',a,'not_authorized_or_configured')
 # MusicBrainz search last, after testing direct operations for ALL albums (below).
 return gid,aid,rid

def mb_test(b,a,gid,aid,rid):
 p='MusicBrainz';root='https://musicbrainz.org/ws/2/'
 if not uid(gid):b.note(p,'lookup',a,'missing_id');return
 d,r=b.call(p,'group lookup',a,root+'release-group/'+gid,dict(fmt='json',inc='artist-credits+releases+genres+url-rels'))
 if r:
  if d.get('id')==gid and exact(a,d.get('title'),credit(d),d.get('first-release-date')):
   b.done(r,fields(group_id=True,release_candidates=d.get('releases'),genre=d.get('genres'),links=d.get('relations')));aid=aid or next((x.get('artist',{}).get('id') for x in d.get('artist-credit',[]) if same(x.get('name'),a['artist'])),None)
  else:b.done(r,status='no_verified_match')
 d,r=b.call(p,'browse editions',a,root+'release',dict(fmt='json',**{'release-group':gid,'inc':'media+labels','limit':30}));rows=select(listrows(d,'releases'),lambda x:same(x.get('title'),a['title']) and str(x.get('date',''))[:4]==year(a));b.done(r,fields(edition_candidates=rows),status='candidates' if rows else 'no_verified_match')
 if not rid and rows:rid=next((x.get('id') for x in rows if x.get('status')=='Official' and uid(x.get('id'))),None)
 if uid(rid):
  d,r=b.call(p,'release lookup',a,root+'release/'+rid,dict(fmt='json',inc='recordings+labels+artist-credits+release-groups+artist-rels+place-rels+recording-rels'))
  if r:
   if not same(a['title'],d.get('title')) or not same(a['artist'],credit(d)) or (d.get('release-group') or {}).get('id')!=gid:b.done(r,status='no_verified_match')
   else:
    tracks=[t for m in listrows(d,'media') for t in listrows(m,'tracks')];count=sum(m.get('track-count',0) or 0 for m in listrows(d,'media'));complete=bool(tracks) and count==len(tracks);roles=' '.join(v.get('type','') for v in listrows(d,'relations'))
    b.done(r,fields(track_count=complete,duration=complete and all(pos(t.get('length') or (t.get('recording') or {}).get('length')) for t in tracks),label=d.get('label-info'),producers='producer' in roles,engineer='engineer' in roles,mixing='mix' in roles,mastering='mastering' in roles,studio='recorded at' in roles),detail=f'{len(tracks)} tracks, edition year {str(d.get("date", ""))[:4]}')
 else:b.note(p,'release lookup',a,'missing_id')
 if uid(aid):
  d,r=b.call(p,'artist lookup',a,root+'artist/'+aid,dict(fmt='json',inc='url-rels+genres'));b.done(r,fields(artist_id=True,links=(d or {}).get('relations'),genre=(d or {}).get('genres')),status='matched' if isinstance(d,dict) and d.get('id')==aid and same(d.get('name'),a['artist']) else 'no_verified_match')

def samples():
 out=[dict(a) for a in FIXED];p=Path('site/data/catalog.json')
 if p.is_file():
  data=json.loads(p.read_text(encoding='utf-8'));keys={(norm(x['artist']),norm(x['title'])) for x in out}
  rows=[a for a in data if a.get('artist') and a.get('title') and year(a).isdigit() and (norm(a['artist']),norm(a['title'])) not in keys]
  for mode in ('recent','classic','missing'):
   candidates=[x for x in rows if (not uid(x.get('mbid')) if mode=='missing' else x.get('kind')==mode and uid(x.get('mbid')))]
   if candidates:
    a=sorted(candidates,key=lambda x:str(x.get('id','')))[0];out.append(dict(artist=a['artist'],title=a['title'],date=a['date'],gid=a.get('mbid') if uid(a.get('mbid')) else None));rows.remove(a)
 return out

def main():
 b=Audit();album_samples=samples();resolved=[]
 for a in album_samples:
  try:resolved.append((a,metadata(b,a)))
  except Exception as e:b.note('audit','provider parsing',a,'adapter_error',detail=type(e).__name__);resolved.append((a,(a.get('gid'),a.get('aid'),a.get('rid'))))
 for a,ids in resolved:
  try:mb_test(b,a,*ids)
  except Exception as e:b.note('MusicBrainz','adapter',a,'adapter_error',detail=type(e).__name__)
 for a in album_samples[:2]:
  d,r=b.call('MusicBrainz','text search',a,'https://musicbrainz.org/ws/2/release-group',dict(fmt='json',query='releasegroup:"'+a['title']+'" AND artist:"'+a['artist']+'"',limit=10));rows=select(listrows(d,'release-groups'),lambda x:exact(a,x.get('title'),credit(x),x.get('first-release-date')));b.done(r,fields(group_id_candidate=rows),status='candidates' if rows else 'no_verified_match')
 try:
  import sys;sys.path.insert(0,str(Path('scripts').resolve()));from discovery import FEEDS,parse_feed
  for label,url in FEEDS.items():
   d,r=b.call(label,'RSS',None,url,kind='xml')
   if r:
    try:
     stats={};parsed=parse_feed(ET.tostring(d,encoding='utf-8'),label,stats);b.done(r,fields(editorial_candidates=parsed),status='matched' if parsed else 'no_candidates',detail=f"entries={stats.get('entries',0)}, candidates={len(parsed)}, parsed artist={sum(bool(x.get('artist')) for x in parsed)}")
    except Exception as e:b.done(r,status='adapter_error',detail=type(e).__name__)
 except ImportError:b.note('Editorial RSS','existing parser',None,'not_available')
 report=['## needle. — auditoria de fontes (sem alterar catálogo)','',f'Amostra: {len(album_samples)} álbuns. Nenhuma resposta bruta, chave, imagem ou metadado de fornecedor é persistido.','', '| Fonte | Operação | Álbum | HTTP | Estado | Campos encontrados | ms | Observações |','|---|---|---|---|---|---|---:|---|']
 def esc(x):return str(x if x is not None else '—').replace('|','/').replace('\n',' ')[:260]
 for r in b.rows:report.append('| '+' | '.join(esc(x) for x in (r['source'],r['operation'],r['album'],r['http'],r['status'],', '.join(r['fields']),r['ms'],r['detail']))+' |')
 report+=['','### Totais por fonte','', '| Fonte | Estados |','|---|---|']
 for p in sorted({r['source'] for r in b.rows}):report.append('| '+esc(p)+' | '+esc(dict(Counter(r['status'] for r in b.rows if r['source']==p)))+' |')
 text='\n'.join(report)+'\n';print(text)
 if os.getenv('GITHUB_STEP_SUMMARY'):
  with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:f.write(text)
if __name__=='__main__':main()
