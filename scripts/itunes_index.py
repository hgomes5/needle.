"""Resolve promotional first-track URLs, never download or cache audio.
The static index stores only track metadata and HTTPS links, for user-gesture playback.
"""
import argparse, datetime as dt, json, re, time, unicodedata, urllib.request, urllib.parse, urllib.error, email.utils
from pathlib import Path
from zoneinfo import ZoneInfo

BASE=Path(__file__).resolve().parents[1]/'site'/'data'
# Verified Apple catalogue identifiers; never store or guess audio URLs.
KNOWN_ALBUMS={('gillaband','pugnello'):6778540217}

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

class TransientError(RuntimeError): pass
class BudgetExhausted(RuntimeError): pass

class Client:
    def __init__(self):
        self.last=0;self.requests=0;self.deadline=time.monotonic()+180
    def wait(self,seconds):
        if time.monotonic()+seconds+12>self.deadline: raise BudgetExhausted('limite de tempo desta execução')
        time.sleep(max(0,seconds))
    def get(self,path,**params):
        url='https://itunes.apple.com/'+path+'?'+urllib.parse.urlencode(dict(params,country='PT'))
        req=urllib.request.Request(url,headers={'User-Agent':'needle/0.3.4 (album discovery; promotional metadata)','Accept':'application/json'})
        for attempt in range(3):
            if self.requests>=35: raise BudgetExhausted('limite de pedidos desta execução')
            self.wait(max(0,3.3-(time.monotonic()-self.last)))
            self.last=time.monotonic();self.requests+=1
            delay=5*(2**attempt)
            try:
                with urllib.request.urlopen(req,timeout=10) as response: data=json.load(response)
                if not isinstance(data,dict) or not isinstance(data.get('results'),list): raise ValueError('resposta sem resultados válidos')
                return data['results']
            except urllib.error.HTTPError as e:
                if e.code not in (408,429,500,502,503,504): raise TransientError(f'HTTP {e.code} em {path}') from e
                reason=f'HTTP {e.code}'
                after=e.headers.get('Retry-After') if e.headers else None
                if after:
                    try: delay=max(delay,float(after))
                    except ValueError:
                        try: delay=max(delay,(email.utils.parsedate_to_datetime(after)-dt.datetime.now(dt.timezone.utc)).total_seconds())
                        except (ValueError,TypeError,OverflowError): pass
            except (urllib.error.URLError,TimeoutError,OSError,ValueError) as e:
                reason=str(e)
            if attempt==2: raise TransientError(f'{path}: {reason}; 3 tentativas')
            print(f'Preview index: {path}: {reason}; nova tentativa {attempt+1}/2 em {delay:.1f}s',flush=True)
            self.wait(delay)

def resolve(a,client):
    known=KNOWN_ALBUMS.get((norm(a['artist']),norm(a['title'])))
    if known:
        rows=client.get('lookup',id=known,entity='song',limit=200)
        for c in candidates(a,rows):
            if c['collectionId']==known:
                result=first_track(a,c,rows)
                if result:return result
    for c in candidates(a,client.get('search',term=a['artist']+' '+a['title'],media='music',entity='album',limit=50))[:3]:
        result=first_track(a,c,client.get('lookup',id=c['collectionId'],entity='song',limit=200))
        if result:return result
    # Independent query shape, not a bypass of API failures: only after successful requests.
    sample=(a.get('sample_tracks') or [None])[0]
    if sample:
        rows=client.get('search',term=a['artist']+' '+sample,media='music',entity='song',limit=50)
        rows=sorted((r for r in rows if same(r.get('artistName'),a['artist']) and type(r.get('collectionId')) is int and r['collectionId']>0),key=lambda r:str(r.get('releaseDate',''))[:4]==str(a.get('date',''))[:4],reverse=True)
        for r in rows:
            c={'collectionId':r['collectionId'],'collectionViewUrl':r.get('collectionViewUrl')}
            result=first_track(a,c,[r])
            if result:return result
    return None

def main():
    p=argparse.ArgumentParser();p.add_argument('--budget',type=int,default=10);args=p.parse_args()
    today=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date();catalog=json.loads((BASE/'catalog.json').read_text());agenda=json.loads((BASE/'agenda.json').read_text());path=BASE/'preview-index.json'
    try:index=json.loads(path.read_text())
    except (OSError,ValueError):index={}
    if not isinstance(index,dict):index={}
    by_id={a['id']:a for a in catalog};priority=[v['id'] for d,v in sorted(agenda.items()) if d>=today.isoformat()][:7]
    index={i:v for i,v in index.items() if i in by_id and isinstance(v,dict)}
    # Upcoming universal editions first, then eligible genre candidates, oldest checked first.
    remaining=sorted((a['id'] for a in catalog if a.get('genre') and a['id'] not in priority),key=lambda i:(index.get(i,{}).get('checked',''),by_id[i].get('kind')!='recent',i))
    client=Client();processed=added=completed=missing=failed=consecutive=0
    for i in dict.fromkeys(priority+remaining):
        if processed>=max(0,args.budget):break
        a=by_id.get(i)
        if not a:continue
        old=index.get(i,{})
        try:age=(today-dt.date.fromisoformat(old.get('checked',''))).days
        except (ValueError,TypeError):age=999
        if same(old.get('album'),a['title']) and same(old.get('artist'),a['artist']) and 0<=age<(7 if old.get('url') else (0 if i in priority else 1)) and (not old.get('url') or (valid_url(old.get('url')) and valid_url(old.get('store'),True) and old.get('title') and (not (a.get('sample_tracks') or [None])[0] or same((a.get('sample_tracks') or [None])[0],old.get('title'))))):continue
        processed+=1
        try:
            r=resolve(a,client);completed+=1;consecutive=0
            if not r:missing+=1
            print('Preview album:',json.dumps({'id':i,'artist':a['artist'],'album':a['title'],'status':'matched' if r else 'no_match','track':r.get('title') if r else None,'catalog_first_track':(a.get('sample_tracks') or [None])[0],'preview_url_present':bool(r and valid_url(r.get('url'))),'audio_host':urllib.parse.urlsplit(r['url']).hostname if r else None},ensure_ascii=False),flush=True)
            if r: index[i]=dict(r,checked=today.isoformat());added+=1
            elif not old.get('url'):index[i]={'album':a['title'],'artist':a['artist'],'checked':today.isoformat()}
            # Keep previous successful links in case a transient empty result occurs.
            tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
        except BudgetExhausted as e:
            failed+=1;print('Preview index: orçamento esgotado; dados preservados:',str(e),flush=True);break
        except TransientError as e:
            failed+=1;consecutive+=1
            print(f'Preview index: {i}: pedido indisponível; dados preservados: {e}',flush=True)
            if consecutive>=2:
                print('Preview index: serviço temporariamente suspenso após 2 álbuns consecutivos com falha.',flush=True);break
            try:client.wait(10)
            except BudgetExhausted:break
    print(f'Preview index: {added} pré-escutas confirmadas; {processed} álbuns tentados; {completed} verificados; {missing} sem correspondência; {failed} com falha; {client.requests} pedidos; {sum(bool(v.get("url")) for v in index.values())} links disponíveis.',flush=True)
if __name__=='__main__':main()
