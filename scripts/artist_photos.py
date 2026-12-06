"""Build local, licensed artist portraits; never mirror rights-reserved photos."""
import hashlib, io, json, re
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler
from PIL import Image, ImageOps
SITE=Path(__file__).resolve().parents[1]/'site'
MAX_BYTES=12*1024*1024

def allowed(url):
    try:
        p=urlparse(url)
        return p.scheme=='https' and p.hostname=='upload.wikimedia.org' and not p.username and not p.password and p.port in (None,443)
    except (ValueError,TypeError):return False

def licensed(p):
    lic=p.get('license','')
    return bool(allowed(p.get('url','')) and p.get('source','').startswith('https://commons.wikimedia.org/') and re.fullmatch(r'CC BY(?:-SA)? (?:[1-4]\.0|2\.5)|CC0(?: 1\.0)?|Public domain|PDM',lic,re.I) and (not lic.upper().startswith('CC BY') or (p.get('author') and p.get('license_url','').startswith('https://creativecommons.org/'))))

class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl):raise ValueError('Unapproved redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(url):
    if not allowed(url):raise ValueError('Unapproved host')
    with build_opener(Redirect()).open(Request(url,headers={'User-Agent':'needle/0.2.8 (public music discovery; licensed Wikimedia portraits)','Accept':'image/*'}),timeout=8) as r:
        data=r.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError('Image too large')
    return data

def prepare(site=SITE,download=fetch,limit=35):
    catalog=json.loads((site/'data/catalog.json').read_text());agenda=json.loads((site/'data/agenda.json').read_text())
    byid={a['id']:a for a in catalog};priority=[byid[v['id']] for _,v in sorted(agenda.items(),reverse=True) if v.get('id') in byid];out=site/'artist-photos';out.mkdir(exist_ok=True)
    index={};seen=set();attempts=0
    for a in priority+catalog:
        for p in (a.get('artist_profiles') or [])+(a.get('artist_fallback') or [])+([a['artist_verified']] if a.get('artist_verified') else []):
            for photo in ([p['photo']] if p.get('photo') else [])+(p.get('photo_alternatives') or []):
                if not licensed(photo):continue
                url=photo['url'];original=photo.get('original_url','')
                if url in seen:continue
                seen.add(url)
                if attempts>=limit:continue
                attempts+=1
                for candidate in dict.fromkeys([url,original]):
                    if not allowed(candidate):continue
                    try:
                        raw=download(candidate)
                        with Image.open(io.BytesIO(raw)) as im:
                            if im.width*im.height>30_000_000:raise ValueError('Too many pixels')
                            im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((900,900))
                            name=hashlib.sha256(raw).hexdigest()+'.webp';im.save(out/name,'WEBP',quality=86)
                        index[url]='artist-photos/'+name
                        if candidate==original:index[original]=index[url]
                        break
                    except Exception as e:print('Portrait unavailable:',str(e)[:150])
    (site/'data/artist-photos.json').write_text(json.dumps(index,ensure_ascii=False));print(f'Artist portraits: {len(index)} local links prepared')
    return index
if __name__=='__main__':prepare()
