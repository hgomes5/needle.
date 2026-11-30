"""Expand a deduplicated catalogue using MusicBrainz's public series relationships."""
import random, re, datetime as dt
SOURCES={
 'bb3d9d84-75b8-4e67-8ad7-dcc38f764bf3':'Rolling Stone · 500 Greatest Albums (2023)',
 '8668518f-4a1e-4802-8b0d-81703ced6418':'Rolling Stone · 500 Greatest Albums (2012)',
 'ec97d21b-c3d0-48d4-9476-f5efbdb5c397':'Rolling Stone · 500 Greatest Albums (2003)',
 '4bc2a338-e1d8-4546-8a61-640da8aaf888':'1001 Albums You Must Hear Before You Die (2005)',
 '0d8822f8-0da9-4a00-8b97-fa7f8683aae4':'1001 Albums You Must Hear Before You Die (2021)',
 'c5412478-1173-490c-a989-bd51f5b7c3aa':'Uncut · 500 Greatest Albums of the 1990s',
 'efbe4c84-5f83-470f-be53-ef4089ef3010':'Pitchfork · 200 Best Albums of the 1960s',
 'f2e5e744-d9a7-41f5-bc95-6ee787122bc1':'Pitchfork · 100 Best Albums of the 1970s',
 '4d544556-8519-4a20-b854-af57256d9717':'Pitchfork · 150 Best Albums of the 1990s',
 'ecae5db8-a33e-45d3-a345-9acab6d5c559':'Pitchfork · 200 Best Albums of the 2010s',
 'd1d985e6-94ea-4c68-a7ac-63b98b6c0318':'Apple Music · 100 Best Albums',
 '9d41d4c2-c72d-41d3-97c3-3fc5cb03e96a':'FACT · 100 Best Albums of the 2000s',
 'd9bc7eab-1e3c-468f-836d-5dc231299d65':'Rolling Stone · 100 Best Albums of the 2000s',
 'be511c94-7051-46c4-b908-c7fae8dd2dfb':'Billboard · 100 Greatest Albums of the 2010s',
 'a0bb9815-4961-4cdb-94e5-c56f99fb14a7':'NME · Greatest Albums of the 2010s',
 'e5826463-0171-4412-ae38-ab9e2275f39e':'Stereogum · 100 Best Albums of the 2010s',
 '28cbc99a-875f-4139-b8b0-f1dd520ec62c':'Vice · 100 Best Albums of the 2010s',
}
SOURCES.update({
 'e546b910-b88f-4c92-b928-29943a68dca8':'Pitchfork · 100 Best Albums of the 2020s So Far',
 '99f36fac-afc4-4702-a21b-a3fc663bd61f':'Pitchfork · 50 Best Albums of 2020',
 'ab03c110-57ab-49ee-92fa-db7323417805':'Pitchfork · 50 Best Albums of 2021',
 '4d1b6f03-a3b3-4389-b0cf-a116ac7ba4ba':'Pitchfork · 100 Best Rap Albums',
})
TARGET=3000

def expand(catalog,day,mb,read,write,key,norm,batch=45):
 if sum(a['kind']=='classic' for a in catalog)>=TARGET:return
 state=read('classic-index.json',{'sources':{},'done':[]});sources=state.setdefault('sources',{});done=set(state.setdefault('done',[]))
 # Cache source memberships, refresh monthly, and allow additional verified series via code.
 for sid,label in SOURCES.items():
  row=sources.get(sid,{})
  if row.get('checked','')>(day-dt.timedelta(days=30)).isoformat():continue
  try:
   rels=mb('series/'+sid,{'inc':'release-group-rels'}).get('relations',[])
   ids=sorted({r['release-group']['id'] for r in rels if r.get('release-group',{}).get('id')})
   if ids:sources[sid]={'checked':day.isoformat(),'ids':ids}
  except Exception as e:print('Series unavailable:',label,e)
 known={key(a) for a in catalog};seen={a.get('mbid') for a in catalog if a.get('mbid')};membership={}
 for sid in SOURCES:
  for gid in sources.get(sid,{}).get('ids',[]):membership.setdefault(gid,[]).append(sid)
 candidates=sorted(set(membership)-done-seen);random.Random('needle-classics-v2').shuffle(candidates)
 added=0
 for gid in candidates[:batch]:
  if sum(a['kind']=='classic' for a in catalog)>=TARGET:break
  try:
   g=mb('release-group/'+gid,{'inc':'artist-credits+genres'});types=set(g.get('secondary-types',[]));date=g.get('first-release-date','')
   if g.get('primary-type')!='Album' or not types<={'Live'}:done.add(gid);continue
   artist=''.join(x.get('name',x.get('artist',{}).get('name',''))+x.get('joinphrase','') for x in g.get('artist-credit',[]));title=g['title']
   if not date or not re.match(r'^\d{4}',date) or int(date[:4])>=day.year or not artist:done.add(gid);continue
   if norm(artist)+'|'+norm(title) in known:done.add(gid);continue
   sid=membership[gid][0];a=dict(id=gid,mbid=gid,artist=artist,title=title,date=date,kind='classic',type='Ao vivo' if 'Live' in types else 'Estúdio',genre=', '.join(x['name'] for x in sorted(g.get('genres',[]),key=lambda x:-x.get('count',0))[:2]),cover=f'https://coverartarchive.org/release-group/{gid}/front-500',source=SOURCES[sid],source_url='https://musicbrainz.org/series/'+sid,comment=f'«{title}», de {artist}, integra a seleção {SOURCES[sid]}.',comment_auto=True,comment_mode='Contexto editorial · aguarda enriquecimento')
   catalog.append(a);known.add(key(a));done.add(gid);added+=1
  except Exception as e:print('Classic candidate retry:',gid,e)
 state['done']=sorted(done);write('classic-index.json',state);print('Classics added:',added,'total:',sum(a['kind']=='classic' for a in catalog),'target:',TARGET,'remaining indexed:',len(set(membership)-done-seen))
