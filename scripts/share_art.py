"""Prepare same-origin cover thumbnails for upcoming public share cards.
Build artifact only; does not mutate agenda/catalog or commit artwork.
"""
import datetime as dt
import json
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from zoneinfo import ZoneInfo

SITE = Path(__file__).resolve().parents[1] / 'site'
MAX_BYTES = 4 * 1024 * 1024
# Limit requests to known public cover providers already used by the catalog.
HOSTS = ('coverartarchive.org', 'archive.org', 'media.pitchfork.com', 'bcbits.com', 'mzstatic.com', 'musicbrainz.org')

def allowed(url):
    p = urlparse(url)
    host = p.hostname or ''
    return p.scheme == 'https' and not p.username and not p.password and p.port in (None, 443) and any(host == x or host.endswith('.' + x) for x in HOSTS)

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise ValueError('redirect outside permitted cover hosts')
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def image_type(data):
    if data.startswith(b'\xff\xd8\xff'): return 'jpg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'): return 'png'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP': return 'webp'
    return None

def fetch_cover(url):
    if not allowed(url): return None
    opener = build_opener(SafeRedirect())
    with opener.open(Request(url, headers={'User-Agent': 'needle-daily/0.2 (public album sharing)', 'Accept': 'image/jpeg,image/png,image/webp'}), timeout=12) as res:
        data = res.read(MAX_BYTES + 1)
    ext = image_type(data)
    return (data, ext) if ext and len(data) <= MAX_BYTES else None

def prepare(site, today, fetch=fetch_cover):
    catalog = {a['id']: a for a in json.loads((site/'data/catalog.json').read_text())}
    agenda = json.loads((site/'data/agenda.json').read_text())
    out = site/'share-art'; out.mkdir(exist_ok=True)
    index = {}
    for i in range(3):
        date = (today + dt.timedelta(days=i)).isoformat()
        a = catalog.get(agenda.get(date, {}).get('id'))
        if not a: continue
        for url in dict.fromkeys(filter(None, (a.get('cover'), a.get('cover_alt')))):
            try:
                result = fetch(url)
                if not result: continue
                data, ext = result
                file = date + '.' + ext
                (out/file).write_bytes(data)
                index[date] = {'id': a['id'], 'file': file}
                break
            except Exception as e:
                print(f'Share cover unavailable for {date}: {e}')
    (out/'index.json').write_text(json.dumps(index, ensure_ascii=False))
    print(f'Share cards: {len(index)} cover(s) prepared.')
    return index

if __name__ == '__main__':
    prepare(SITE, dt.datetime.now(ZoneInfo('Europe/Lisbon')).date())
