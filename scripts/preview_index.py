"""Index explicitly authorized first-track reveal audio; no audio downloads.
Optional Jamendo matching (requires app-specific approved client ID and CC BY/CC0).
"""
import argparse, datetime as dt, json, os, re, time, unicodedata, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from zoneinfo import ZoneInfo
BASE=Path(__file__).resolve().parents[1]/'site'/'data'

def norm(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(value or '')).lower() if c.isalnum())
def same(a,b): return bool(norm(a)) and norm(a)==norm(b)
def url(value):
    try:
        u=urllib.parse.urlsplit(value or '')
        return value if u.scheme=='https' and u.hostname and not (u.username or u.password or u.port) else None
    except (ValueError,TypeError):return None
def license_url(value):
    if not isinstance(value,str):return None
    value=value.replace('http://creativecommons.org/','https://creativecommons.org/',1)
    return value if re.fullmatch(r'https://creativecommons\.org/(?:licenses/by/[1-4]\.0|publicdomain/zero/1\.0)/?',value) else None

def valid(a,r):
    if not isinstance(r,dict) or not same(a.get('title'),r.get('album')) or not same(a.get('artist'),r.get('artist')):return None
    if r.get('disc')!=1 or r.get('track')!=1 or r.get('starts_at')!=0 or not all(r.get(k) for k in ('title','credit','provider')):return None
    if not same(str(a.get('date',''))[:4],str(r.get('release_year',''))):return None
    sample=(a.get('sample_tracks') or [None])[0]
    if sample and not same(sample,r.get('title')):return None
    if not url(r.get('url')) or not url(r.get('source')):return None
    lic=license_url(r.get('license_url'))
    if not lic and not (r.get('permission')=='audiovisual' and url(r.get('permission_url'))):return None
    if r.get('provider')=='Jamendo':
        if not lic or not (urllib.parse.urlsplit(r['url']).hostname or '').endswith('.jamendo.com') or not r['source'].startswith('https://www.jamendo.com/track/'):return None
    return dict(r,license_url=lic or r.get('permission_url'))

def jamendo_match(a,rows,today):
    # Match exact album/artist/year and confirmed first-track name. Never substitute a similar song.
    sample=(a.get('sample_tracks') or [None])[0]
    if not sample:return None
    matches=[]
    for album in rows:
        if not same(album.get('name'),a.get('title')) or not same(album.get('artist_name'),a.get('artist')) or str(album.get('releasedate',''))[:4]!=str(a.get('date',''))[:4]:continue
        tracks=album.get('tracks') or []
        if str(a.get('track_count','')).isdigit() and len(tracks)!=int(a['track_count']):continue
        first=[t for t in tracks if str(t.get('position'))=='1']
        if len(first)!=1:continue
        t=first[0];tid=str(t.get('id',''))
        if not tid.isdigit() or not same(t.get('name'),sample):continue
        r=valid(a,{'album':a['title'],'artist':a['artist'],'release_year':str(a['date'])[:4],'title':t['name'],'track':1,'disc':1,'starts_at':0,'credit':a['artist'],'provider':'Jamendo','url':t.get('audio'),'source':'https://www.jamendo.com/track/'+tid,'license_url':t.get('license_ccurl'),'checked':today})
        if r:matches.append(r)
    # A duplicate/ambiguous edition is not a verified match.
    return matches[0] if len(matches)==1 else None

def jamendo(a,client_id):
    query=urllib.parse.urlencode({'client_id':client_id,'format':'json','artist_name':a['artist'],'limit':50,'type':'album','audioformat':'mp31'})
    req=urllib.request.Request('https://api.jamendo.com/v3.0/albums/tracks/?'+query,headers={'User-Agent':'needle/0.3.3 (music discovery)'} )
    with urllib.request.urlopen(req,timeout=12) as res: result=json.load(res)
    if result.get('headers',{}).get('status')!='success':raise ValueError('Jamendo: resposta sem sucesso')
    return result.get('results') or []

def read_json(path,default):
    try:return json.loads(path.read_text())
    except (OSError,ValueError):return default

def main():
    p=argparse.ArgumentParser();p.add_argument('--budget',type=int,default=10);args=p.parse_args()
    today=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date();now=today.isoformat();catalog=read_json(BASE/'catalog.json',[]);agenda=read_json(BASE/'agenda.json',{});path=BASE/'reveal-audio-index.json';state_path=BASE/'reveal-audio-state.json'
    old=read_json(path,{});old=old if isinstance(old,dict) else {};state=read_json(state_path,{});state=state if isinstance(state,dict) else {};curated=read_json(BASE/'licensed-previews.json',{});curated=curated if isinstance(curated,dict) else {};by_id={a['id']:a for a in catalog};index={};client=os.getenv('JAMENDO_CLIENT_ID','').strip();added=0;attempts=0;errors=0;no_match=0
    for i,a in by_id.items():
        r=valid(a,a.get('reveal_preview')) or valid(a,curated.get(i));previous=valid(a,old.get(i))
        if r:index[i]=r;continue
        if previous and previous.get('provider')=='Jamendo' and client:
            try:age=(today-dt.date.fromisoformat(previous.get('checked',''))).days
            except (ValueError,TypeError):age=999
            if 0<=age<7:index[i]=previous
        # Old promotional URLs are deliberately not eligible for audiovisual reveal.
    if client:
        priority=[v['id'] for d,v in sorted(agenda.items()) if d>=now][:7]
        order=list(dict.fromkeys(priority+sorted(by_id,key=lambda i:(by_id[i].get('kind')!='recent',state.get(i,''),i))))
        for i in order:
            if attempts>=max(0,args.budget) or errors>=2:break
            a=by_id.get(i)
            if not a or i in index or not (a.get('sample_tracks') or [None])[0]:continue
            try:recent_check=(today-dt.date.fromisoformat(state.get(i,''))).days<7
            except (TypeError,ValueError):recent_check=False
            if recent_check:continue
            attempts+=1
            try:
                r=jamendo_match(a,jamendo(a,client),now);state[i]=now
                if r:index[i]=r;added+=1
                else:no_match+=1
            except (OSError,ValueError,TimeoutError) as e:
                # Do not log request URLs (may contain the client ID).
                errors+=1;print('Preview Jamendo: pedido indisponível:',type(e).__name__,flush=True)
            time.sleep(2)
    for dest,values in ((path,index),(state_path,{i:v for i,v in state.items() if i in by_id})):
        tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(values,ensure_ascii=False,indent=2)+'\n');tmp.replace(dest)
    print(f'Preview index: {len(index)} primeiras faixas autorizadas; Jamendo={"ativo" if client else "não configurado"}; {added} novas; {attempts} pedidos; {no_match} sem correspondência; {errors} falhas.',flush=True)
if __name__=='__main__':main()
