"""Resolve promotional first-track URLs, never download or cache audio.
The static index stores only track metadata and HTTPS links, for user-gesture playback.
"""
import argparse, datetime as dt, json, re, time, unicodedata, urllib.request, urllib.parse
from pathlib import Path
from zoneinfo import ZoneInfo

BASE=Path(__file__).resolve().parents[1]/'site'/'data'

def norm(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(value or '')).lower() if c.isalnum())
def same(x,y): return bool(norm(x)) and norm(x)==norm(y)
def valid_url(value,store=False):
    try:
        u=urllib.parse.urlsplit(value or '');h=u.hostname or ''
        if u.scheme!='https' or u.username or u.password or u.port: return False
        if store: return h in ('music.apple.com','itunes.apple.com') and '/album/' in u.path
        return any(h==s or h.endswith('.'+s) for s in ('itunes.apple.com','mzstatic.com'))
    except (ValueError,TypeError): return False

def candidates(a,rows):
    y=str(a.get('date',''))[:4];count=str(a.get('track_count',''))
    return sorted((r for r in rows if r.get('wrapperType')=='collection' and r.get('collectionType')=='Album' and same(r.get('collectionName'),a['title']) and same(r.get('artistName'),a['artist']) and type(r.get('collectionId')) is int and r['collectionId']>0),key=lambda r:4*(str(r.get('releaseDate',''))[:4]==y)+2*(bool(count) and str(r.get('trackCount',''))==count),reverse=True)

def first_track(a,c,rows):
    sample=(a.get('sample_tracks') or [None])[0]
    for r in rows:
        if r.get('wrapperType')!='track' or r.get('kind')!='song' or r.get('collectionId')!=c['collectionId'] or r.get('discNumber')!=1 or r.get('trackNumber')!=1 or not same(r.get('collectionName'),a['title']) or (sample and not same(r.get('trackName'),sample)): continue
        url=r.get('previewUrl');store=r.get('trackViewUrl')
        if not valid_url(store,True): store=c.get('collectionViewUrl')
        if valid_url(url) and valid_url(store,True): return {'url':url,'store':store,'title':r.get('trackName') or 'Faixa 1','album':a['title'],'artist':a['artist']}
    return None

class Client:
    def __init__(self): self.last=0;self.requests=0
    def get(self,path,**params):
        if self.requests>=35: raise RuntimeError('limite de pedidos desta execução')
        time.sleep(max(0,3.3-(time.monotonic()-self.last)))
        self.last=time.monotonic();self.requests+=1
        url='https://itunes.apple.com/'+path+'?'+urllib.parse.urlencode(dict(params,country='PT'))
        req=urllib.request.Request(url,headers={'User-Agent':'needle/0.3.2 (album discovery; promotional metadata)','Accept':'application/json'})
        with urllib.request.urlopen(req,timeout=8) as response: data=json.load(response)
        if not isinstance(data.get('results'),list): raise ValueError('resposta sem resultados válidos')
        return data['results']

def resolve(a,client):
    for c in candidates(a,client.get('search',term=a['artist']+' '+a['title'],media='music',entity='album',limit=50))[:3]:
        result=first_track(a,c,client.get('lookup',id=c['collectionId'],entity='song',limit=200))
        if result:return result
    return None

def main():
    p=argparse.ArgumentParser();p.add_argument('--budget',type=int,default=10);args=p.parse_args()
    today=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date();catalog=json.loads((BASE/'catalog.json').read_text());agenda=json.loads((BASE/'agenda.json').read_text());path=BASE/'preview-index.json'
    try:index=json.loads(path.read_text())
    except (OSError,ValueError):index={}
    if not isinstance(index,dict):index={}
    by_id={a['id']:a for a in catalog};priority=[v['id'] for d,v in sorted(agenda.items()) if d>=today.isoformat()][:7]
    # Upcoming universal editions first, then eligible genre candidates, oldest checked first.
    remaining=sorted((a['id'] for a in catalog if a.get('genre') and a['id'] not in priority),key=lambda i:(index.get(i,{}).get('checked',''),by_id[i].get('kind')!='recent',i))
    index={i:v for i,v in index.items() if i in by_id and isinstance(v,dict)};client=Client();processed=added=0
    for i in dict.fromkeys(priority+remaining):
        if processed>=max(0,args.budget):break
        a=by_id.get(i)
        if not a:continue
        old=index.get(i,{})
        try:age=(today-dt.date.fromisoformat(old.get('checked',''))).days
        except (ValueError,TypeError):age=999
        if same(old.get('album'),a['title']) and same(old.get('artist'),a['artist']) and 0<=age<(7 if old.get('url') else 2):continue
        processed+=1
        try:
            r=resolve(a,client)
            if r: index[i]=dict(r,checked=today.isoformat());added+=1
            elif not old.get('url'):index[i]={'album':a['title'],'artist':a['artist'],'checked':today.isoformat()}
            # Keep previous successful links in case a transient empty result occurs.
            tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
        except Exception as e:
            print('Preview index: pedido indisponível; dados existentes preservados:',str(e),flush=True);break
    print(f'Preview index: {added} pré-escutas confirmadas; {processed} álbuns verificados; {client.requests} pedidos; {sum(bool(v.get("url")) for v in index.values())} links disponíveis.',flush=True)
if __name__=='__main__':main()
