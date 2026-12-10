"""Build small same-origin history thumbnails; reuse the Actions cache across builds."""
import argparse, datetime as dt, hashlib, io, json
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageOps
from share_art import fetch_cover, SITE

def prepare(site, today, budget=24, fetch=fetch_cover):
    catalog = {a['id']: a for a in json.loads((site/'data/catalog.json').read_text())}
    agenda = json.loads((site/'data/agenda.json').read_text())
    out = site/'collection-art'; out.mkdir(exist_ok=True)
    ids = list(dict.fromkeys(v['id'] for d,v in sorted(agenda.items(),reverse=True) if d <= today.isoformat() and v.get('id')))[:365]
    index, wanted, attempted = {}, set(), 0
    for id in ids:
        a = catalog.get(id, {}); urls = list(dict.fromkeys(u for u in (a.get('cover'), a.get('cover_alt')) if isinstance(u,str) and u))
        if not urls: continue
        # Content key changes when cover metadata changes, but not when album credits change.
        name = hashlib.sha256(json.dumps(urls).encode()).hexdigest()+'.webp'
        wanted.add(name); file=out/name
        if not file.exists() and attempted < budget:
            attempted += 1
            for url in urls:
                try:
                    response=fetch(url)
                    if not response: continue
                    with Image.open(io.BytesIO(response[0])) as im:
                        if im.width*im.height > 25_000_000: continue
                        im=ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((400,400),Image.Resampling.LANCZOS)
                        tmp=file.with_suffix('.tmp'); im.save(tmp,format='WEBP',quality=83); tmp.replace(file)
                    break
                except Exception as exc: print(f'Collection thumbnail unavailable for {id}: {exc}')
        if file.is_file() and file.stat().st_size: index[id]={'file':name,'cover':a.get('cover')}
    for file in out.glob('*.webp'):
        if file.name not in wanted: file.unlink()
    (out/'index.json').write_text(json.dumps(index,ensure_ascii=False))
    print(f'Collection thumbnails: {len(index)}/{len(ids)} available; {attempted} attempted.')
    return index

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--budget',type=int,default=24);a=p.parse_args()
    prepare(SITE,dt.datetime.now(ZoneInfo('Europe/Lisbon')).date(),max(0,a.budget))
