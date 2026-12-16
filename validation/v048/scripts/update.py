"""Append-only public daily agenda, discovery and independent metadata enrichment."""
import argparse, datetime as dt, json, os, random, time
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo
from enrichment import curated, enrich as rich_enrich
from nextgen import listening_note
from discovery import SourceClient, bootstrap, collect, cutoff, kind_for, key, norm, query_group, TARGET_CLASSIC, TARGET_RECENT
ROOT=Path(__file__).resolve().parents[1]/'site/data'
PROFILE_CACHE={}

def read(name,default):
 p=ROOT/name;return json.loads(p.read_text()) if p.exists() else default

def write(name,value):
 ROOT.mkdir(parents=True,exist_ok=True);p=ROOT/name;tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');tmp.replace(p)

def eligible(a,day,kind):
 # "kind" is recalculated from release date for new picks; existing agenda entries remain unchanged.
 return kind_for(a,day)==kind

def schedule(catalog,agenda,day,horizon=2,fallback=True,metadata=None,ready_ids=None):
 used={x['id'] for x in agenda.values()};start=dt.date(2026,11,30)
 for delta in range(horizon+1):
  d=day+dt.timedelta(days=delta);s=d.isoformat()
  if s in agenda:continue
  block,index=divmod((d-start).days,10);slots=['recent']*7+['classic']*3
  random.Random('needle-slot-v1:'+str(block)).shuffle(slots);wanted=slots[index]
  pool=[a for a in catalog if a['id'] not in used and eligible(a,d,wanted)]
  actual=wanted
  if not pool and fallback:
   actual='classic' if wanted=='recent' else 'recent';pool=[a for a in catalog if a['id'] not in used and eligible(a,d,actual)]
  if not pool:print('::warning::No unused album for',s,'requested',wanted);continue
  # Never choose an album with unknown date/type; seed and import require original album or live type.
  if ready_ids is not None:
   preferred=[a for a in pool if a['id'] in ready_ids]
   if preferred:pool=preferred
  elif metadata:
   from core_metadata import selection_ready
   preferred=[a for a in pool if selection_ready(a,metadata.get(a['id'],{})) and metadata[a['id']].get('identity')==[norm(a.get('artist')),norm(a.get('title')),str(a.get('date',''))[:4]]]
   if preferred:pool=preferred
  pool.sort(key=lambda a:a['id']);pick=random.Random('needle-album-v1:'+s).choice(pool)
  agenda[s]={'id':pick['id'],'kind':actual};used.add(pick['id'])
  if actual!=wanted:
   agenda[s]['requested_kind']=wanted;print('::warning::Quota fallback',s,wanted,'->',actual)
 return dict(sorted(agenda.items()))

def report_health(catalog,agenda,day,report):
 available={a['id']:a for a in catalog};used={v['id'] for v in agenda.values()};counts=Counter();genres=Counter();excluded=Counter()
 for a in catalog:
  kind=kind_for(a,day)
  if kind:counts[kind]+=1
  if a['id'] in used:excluded['reserved_or_past']+=1;continue
  if not kind:excluded['uncertain_or_future_date']+=1;continue
  counts['available_'+kind]+=1
  if not a.get('genre'):excluded['missing_genre']+=1;continue
  for g in set(x.strip() for x in a['genre'].split(',') if x.strip()):genres[g]+=1
 missing=[(day+dt.timedelta(days=i)).isoformat() for i in range(3) if (day+dt.timedelta(days=i)).isoformat() not in agenda]
 report.update(total=len(catalog),counts=dict(counts),genres=dict(sorted(genres.items())),excluded=dict(excluded),classified=sum(bool(a.get('genre')) for a in catalog),missing_days=missing,targets={'classic':TARGET_CLASSIC,'recent':TARGET_RECENT})
 print('Discovery health:',json.dumps({k:v for k,v in report.items() if k not in ('sources','genres')},ensure_ascii=False),flush=True)
 warnings=[]
 if not report.get('added_online'):warnings.append('No online albums added this run (see source diagnostics).')
 if counts['available_recent']<42:warnings.append('Low recent-album reserve (<42; about 60 days at 70%).')
 if not report.get('added_online_by_kind',{}).get('recent'):warnings.append('No new recent albums collected this run.')
 if counts['available_classic']<14:warnings.append('Low historical reserve (<14).')
 if missing:warnings.append('Missing public agenda dates: '+', '.join(missing))
 report['warnings']=warnings
 for w in warnings:print('::warning::'+w,flush=True)
 path=os.getenv('GITHUB_STEP_SUMMARY')
 if path:
  with open(path,'a') as f:
   f.write('## needle. — saúde do catálogo\n\n'+f'- Total: {len(catalog)}; novos da reserva: {report.get("added_seed",0)}; novos online: {report.get("added_online",0)}\n- Recentes disponíveis: {counts["available_recent"]}; históricos disponíveis: {counts["available_classic"]}\n- Classificados: {report["classified"]}/{len(catalog)}; géneros distintos disponíveis: {len(genres)}\n- Candidatos indexados: {report.get("indexed",0)}; pendentes: {report.get("pending_index",0)}\n')
   f.write('- Novos online por tipo: '+str(report.get('added_online_by_kind',{}))+'\n- Géneros recuperados: '+str(report.get('genres_repaired',0))+'\n- Pedidos por fase: '+str(report.get('requests_by_stage',{}))+'\n- Hosts suspensos: '+str(report.get('blocked_hosts',[]))+'\n')
   for w in warnings:f.write('- ⚠ '+w+'\n')
   f.write('\n### Fontes\n\n| Fonte | Estado | Candidatos / erro |\n|---|---|---|\n')
   for r in report.get('sources',[])[:150]:f.write('| '+str(r['source']).replace('|','/')+' | '+r['status']+' | '+str(r.get('candidates',r.get('error',r.get('reason','')))).replace('|','/').replace('\n',' ')[:200]+' |\n')
 return report

def migrate(catalog,day):
 n=0
 for a in catalog:
  k=kind_for(a,day)
  if k and k!=a.get('kind'):a['kind']=k;n+=1
 return n

def enrich_queue(catalog,agenda,day,client,budget=10,target_ids=None):
 client.stage_limit('enrichment',24)
 completed=0;attempted=0;attempted_ids=[];completed_ids=[]
 from core_metadata import valid_id, exact
 core_index_path=ROOT.parent/'core-metadata/index.json'
 core_index=json.loads(core_index_path.read_text()) if core_index_path.is_file() else {}
 priority={v['id']:d for d,v in sorted(agenda.items(),reverse=True)}
 def order(a):
  d=priority.get(a['id']);age=abs((dt.date.fromisoformat(d)-day).days) if d else 99999
  return (0 if age<=3 else 1,0 if kind_for(a,day)=='recent' else 1,0 if not a.get('genre') else 1,0 if not a.get('metadata_checked') else 1,a.get('enrichment_attempt',''),a.get('metadata_checked',''),age,a['id'])
 def needs(a):
  last=a.get('metadata_checked','');return not last or not a.get('genre') or not a.get('profile_v4') or (not a.get('spotify') and last<=(day-dt.timedelta(days=7)).isoformat()) or last<=(day-dt.timedelta(days=30)).isoformat()
 for a in sorted([a for a in catalog if (a['id'] in target_ids if target_ids is not None else needs(a) and a.get('enrichment_attempt')!=day.isoformat())],key=order)[:budget]:
  if 'musicbrainz.org' in client.blocked or client.stage_requests['enrichment']>=24:break
  attempted+=1;attempted_ids.append(a['id'])
  a['enrichment_attempt']=day.isoformat()
  try:
   gid=a.get('mbid') or core_index.get(a['id'],{}).get('group')
   if not valid_id(gid):gid=None
   if not gid:
    g=query_group(client,a);gid=g['id'] if g else None
   if not gid:raise ValueError('release group not yet matched')
   g=client.mb('release-group/'+gid,{'inc':'artist-credits+releases+genres+url-rels'})
   if g.get('id')!=gid or not exact(a,g):raise ValueError('release group identity not confirmed')
   rich_enrich(a,g,client.mb,client.fetch,PROFILE_CACHE)
   listening_note(a)
   if 'musicbrainz.org' in client.blocked or client.stage_requests['enrichment']>=24:raise RuntimeError('enrichment partially completed; will resume')
   a['metadata_checked']=day.isoformat();a['spotify_checked']=day.isoformat();a['spotify_v3_checked']=day.isoformat();completed+=1;completed_ids.append(a['id'])
  except Exception as e:print('::warning::Enrichment retry:',a['id'],e,flush=True)
  write('catalog.json',catalog)
 curated(catalog);write('catalog.json',catalog)
 report={'date':day.isoformat(),'attempted':attempted,'completed':completed,'attempted_ids':attempted_ids,'completed_ids':completed_ids,'classified':sum(bool(a.get('genre')) for a in catalog),'total':len(catalog),'requests':dict(client.requests),'blocked_hosts':sorted(client.blocked)}
 write('enrichment-health.json',report);print('Enrichment health:',json.dumps(report,ensure_ascii=False),flush=True);return report

def main():
 p=argparse.ArgumentParser();p.add_argument('--offline',action='store_true');p.add_argument('--day');p.add_argument('--phase',choices=['all','collect','enrich'],default='all');p.add_argument('--budget',type=int,default=180);args=p.parse_args();day=dt.date.fromisoformat(args.day) if args.day else dt.datetime.now(ZoneInfo('Europe/Lisbon')).date()
 catalog=read('catalog.json',[]);agenda=read('agenda.json',{});client=SourceClient()
 if args.phase in ('all','collect'):
  curated(catalog);report={'date':day.isoformat(),'added_seed':bootstrap(catalog,day),'added_online':0,'sources':[]}
  report['reclassified']=migrate(catalog,day)
  # Persist immediately, even when every network source fails.
  write('catalog.json',catalog)
  if not args.offline:
   state=read('classic-index.json',{'sources':{},'done':[]})
   def checkpoint(s):
    write('catalog.json',catalog);write('classic-index.json',s)
   try:collect(catalog,day,client,state,report,checkpoint,budget=max(0,min(args.budget,350)))
   except Exception as e:print('::warning::Discovery interrupted; retaining partial imports:',e);report['sources'].append({'source':'Discovery','status':'error','error':str(e)})
  from extra_enrichment import load as load_metadata
  metadata=load_metadata(ROOT.parent.parent/'.needle-cache/core-metadata.json',{})
  if not isinstance(metadata,dict):metadata={}
  from metadata_pipeline import effective_coverage,authorized_durable
  # The workflow supplies provider permissions before scheduling. Expired and
  # temporary Discogs data never increase selection readiness.
  _,ready_ids,_=effective_coverage(catalog,metadata,authorized_durable(catalog,ROOT.parent.parent/'.needle-cache'),int(time.time()))
  agenda=schedule(catalog,agenda,day,metadata=metadata,ready_ids=ready_ids);write('catalog.json',catalog);write('agenda.json',agenda)
  report['requests']=dict(client.requests);report['blocked_hosts']=sorted(client.blocked);report['mb_collection_block']=getattr(client,'mb_collection_block',None);write('discovery-health.json',report_health(catalog,agenda,day,report))
 if args.phase in ('all','enrich') and not args.offline:
  from metadata_pipeline import Pipeline,review
  pipeline=Pipeline(ROOT.parent,ROOT.parent.parent/'.needle-cache')
  if 'musicbrainz.org' in client.blocked:pipeline.core_client.blocked.add('musicbrainz.org')
  review(pipeline,1,24,publication=True)
if __name__=='__main__':main()
