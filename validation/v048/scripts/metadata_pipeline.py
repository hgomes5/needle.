"""One album/artist enrichment pipeline for publication and catalogue review.
Review targets existing IDs only, never runs discovery or changes the agenda.
The provider-specific clients retain independent request budgets and circuits.
"""
import argparse, datetime as dt, json, os, time
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo
import core_metadata as core
import field_metadata as field
import extra_enrichment as extra
from extra_enrichment import load, save, normal

BASE=Path(__file__).resolve().parents[1]
VERSION=1

def identity(a):return [normal(a.get('artist')),normal(a.get('title')),str(a.get('date',''))[:4]]

def priority(a,agenda,day):
 dates=[]
 for d,v in agenda.items():
  if v.get('id')!=a['id']:continue
  try:dates.append((dt.date.fromisoformat(d)-day).days)
  except ValueError:continue
 return min((0 if x==0 else 1 if x==1 else 2 if 0<x<=7 else 3 if -5<=x<0 else 4,abs(x)) for x in dates) if dates else (5,999)

def choose(catalog,agenda,state,day,seen,budget,now,entries=None,field_migration=False):
 def order(a):
  v=state.get(a['id'],{});p,age=priority(a,agenda,day)
  return (0 if p<=1 else 1, bool(v),p,int(v.get('checked',0)),age,a['id'])
 def direct_retry(a):
  v=state.get(a['id'],{});e=(entries or {}).get(a['id'],{})
  return bool(v and v.get('retry') and int(v.get('direct_revision',0))<2 and not all(e.get('fields',{}).get(k) or a.get(k) for k in ('label','duration','track_count')) and any(core.hints(a,{'group':e.get('group')})))
 eligible=[a for a in catalog if a['id'] not in seen and (a['id'] not in state or state[a['id']].get('retry') and (now-state[a['id']].get('checked',0)>=12*3600 or direct_retry(a) or (field_migration and int(state[a['id']].get('field_revision',0))<1)))]
 ordered=sorted(eligible,key=order);urgent=[a for a in ordered if priority(a,agenda,day)[0]<=1]
 rest=[a for a in ordered if a not in urgent];recover=[a for a in rest if direct_retry(a) or (field_migration and a['id'] in state and int(state[a['id']].get('field_revision',0))<1 and not all((entries or {}).get(a['id'],{}).get('fields',{}).get(k) or a.get(k) for k in ('duration','track_count')))]
 selected=urgent[:budget];selected+=recover[:max(0,(budget-len(selected))//2)]
 selected+=( [a for a in rest if a not in selected] )[:budget-len(selected)]
 return [a['id'] for a in selected]


class Pipeline:
 def __init__(self,site,cache,legacy=None,core_client=None,extra_client=None,apple_client=None):
  self.site=site;self.cache=cache;self.day=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date()
  # Deferred import keeps the module testable against the exact stage interfaces.
  if legacy is None:
   import update as legacy
  self.legacy=legacy;self.legacy.ROOT=site/'data';self.legacy_client=legacy.SourceClient()
  self.core_client=core_client or core.Client();self.extra_client=extra_client or extra.Client()
  self.apple_client=apple_client if apple_client is not None else (field.AppleClient() if core_client is None else None)
  if self.apple_client is not None:self.core_client.field_first=True
 def run_batch(self,ids=None,restart=False):
  catalog=load(self.site/'data/catalog.json',[]);agenda=load(self.site/'data/agenda.json',{})
  selected=set(ids) if ids is not None else None;size=len(ids) if ids is not None else None
  report={'errors':{},'core_ids':[],'extra':{},'legacy':{}}
  if ids is None and self.apple_client is not None:
   state=load(self.cache/'metadata-review.json',{}).get('albums',{});entries=load(self.cache/'core-metadata.json',{})
   selected=set(choose(catalog,agenda,state,self.day,set(),24,int(time.time()),entries,field_migration=True));size=len(selected)
   # Include today's and tomorrow's missing records even if a recent attempt failed.
   urgent={a['id'] for a in catalog if priority(a,agenda,self.day)[0]<=1 and not core.selection_ready(a,entries.get(a['id'],{}))}
   selected.update(urgent);size=len(selected)

  mb_before=Counter(getattr(self.core_client,'mb_requests',{}));mb_ok_before=Counter(getattr(self.core_client,'mb_success',{}));mb_fail_before=Counter(getattr(self.core_client,'mb_failures',{}));mb_retry_before=Counter(getattr(self.core_client,'mb_retries',{}));mb_recovered_before=Counter(getattr(self.core_client,'mb_recovered',{}))
  # Discovery's host-wide flag cannot distinguish a search failure from a lookup failure.
  # The common metadata client owns all MB circuits in this process, including legacy calls.
  # Transient errors are retried once, then isolated to the affected operation.
  mb_host='musicbrainz.org'
  if ids is None:
   previous=load(self.site/'data/discovery-health.json',{})
   failure=previous.get('mb_collection_block') or {}
   # Collection and enrichment are separate processes. Respect recent known rate-limit
   # and lookup failures. For a known search/browse 503, only that operation stays open.
   if failure.get('at') and 0<=time.time()-failure['at']<3600:
    scope=mb_host+':'+failure['operation'] if failure.get('operation') in ('search','browse','lookup') and failure.get('status')==503 and not failure.get('retry_after') else mb_host
    self.core_client.blocked.add(scope);self.core_client.block_reasons.setdefault(scope,'Collection: '+str(failure.get('status')))
  if hasattr(self.legacy_client,'mb') and isinstance(self.core_client,core.Client):
   def shared_mb(path,params):
    lc=self.legacy_client;cc=self.core_client
    if lc.stage_requests['enrichment']>=24:raise RuntimeError('legacy enrichment budget')
    before=cc.stats[mb_host];errors_before=sum(cc.errors.values())
    try:
     parts=path.split('/',1);return cc.mb(parts[0],parts[1] if len(parts)>1 else None,**params)
    finally:
     n=cc.stats[mb_host]-before;lc.requests[mb_host]+=n;lc.stage_requests['enrichment']+=n
     lc.failures[mb_host]+=sum(cc.errors.values())-errors_before
     if mb_host in cc.blocked:lc.blocked.add(mb_host)
   self.legacy_client.mb=shared_mb
  if self.apple_client is not None:
   self.apple_client.deadline=time.monotonic()+210;self.apple_client.stats=Counter();self.apple_client.errors=Counter();self.apple_client.outcomes=Counter()
  self.core_client.deadline=time.monotonic()+(600 if self.apple_client is not None else 390);self.core_client.stats=Counter();self.core_client.errors=Counter();visited=set()
  try:
   core.build(self.site,self.cache/'core-metadata.json',size if size is not None else 24,self.core_client,restart_refresh=restart,seen=visited,summarize=False,target_ids=selected,apple_client=self.apple_client)
  except Exception as e:report['errors']['core']=type(e).__name__;print('::warning::Core enrichment:',type(e).__name__,flush=True)
  report['apple']={'requests':dict(self.apple_client.stats),'errors':dict(self.apple_client.errors),'outcomes':dict(self.apple_client.outcomes)} if self.apple_client is not None else {};report['core_ids']=sorted(visited);report['core_requests']=dict(self.core_client.stats);report['core_failures']=dict(self.core_client.errors);report['core_blocked']=dict(self.core_client.block_reasons)
  if 'musicbrainz.org' in self.core_client.blocked:self.legacy_client.blocked.add('musicbrainz.org')
  # Keep a bounded, separate legacy stage budget while retaining shared rate limit and memo.
  self.core_client.deadline=time.monotonic()+120;self.core_client.stats=Counter();self.core_client.errors=Counter()
  self.legacy_client.stage_requests['enrichment']=0
  legacy_before=Counter(getattr(self.legacy_client,'requests',{}));legacy_failures_before=Counter(getattr(self.legacy_client,'failures',{}))
  try:
   legacy_ids=selected
   if self.apple_client is not None:
    legacy_ids={a['id'] for a in catalog if (selected is None or a['id'] in selected) and (not a.get('spotify') or not a.get('tidal') or not a.get('profile_v4'))}
   report['legacy']=self.legacy.enrich_queue(catalog,agenda,self.day,self.legacy_client,budget=min(3,len(legacy_ids)) if self.apple_client is not None else size if size is not None else 10,target_ids=legacy_ids) or {}
  except Exception as e:report['errors']['legacy']=type(e).__name__;print('::warning::Legacy enrichment:',type(e).__name__,flush=True)
  report['legacy_requests']=dict(Counter(getattr(self.legacy_client,'requests',{}))-legacy_before);report['legacy_failures']=dict(Counter(getattr(self.legacy_client,'failures',{}))-legacy_failures_before)
  report['core_blocked']=dict(self.core_client.block_reasons)
  # Same authorized supplementary providers with the SAME target list during review.
  # Their circuit is independent. A failed core never prevents this stage.
  self.extra_client.deadline=time.monotonic()+210;self.extra_client.stats=Counter();self.extra_client.errors=Counter()
  try:extra.build(self.site,self.cache/'extra-enrichment.json',size if size is not None else 10,self.extra_client,target_ids=selected,diagnostics=report['extra'])
  except Exception as e:report['errors']['extra']=type(e).__name__;print('::warning::Supplementary enrichment:',type(e).__name__,flush=True)
  report['mb_routes']=dict(Counter(getattr(self.core_client,'mb_requests',{}))-mb_before);report['mb_route_success']=dict(Counter(getattr(self.core_client,'mb_success',{}))-mb_ok_before);report['mb_route_failures']=dict(Counter(getattr(self.core_client,'mb_failures',{}))-mb_fail_before)
  report['mb_retries']=dict(Counter(getattr(self.core_client,'mb_retries',{}))-mb_retry_before);report['mb_recovered']=dict(Counter(getattr(self.core_client,'mb_recovered',{}))-mb_recovered_before)
  print('Metadata pipeline batch:',json.dumps(report,ensure_ascii=False),flush=True);return report

ESSENTIAL=('label','duration','track_count','bio')
def known(v):
 return bool(v) and str(v).strip().lower() not in ('','unknown','desconhecido','não disponível','n/a','—','-','0','null')
def useful_bio(p):
 return known(p.get('bio')) and p.get('bio_source')!=p.get('source') and not any(x in str(p['bio']).lower() for x in ('descrição biográfica ainda não disponível','biografia indisponível'))
def effective_coverage(catalog,entries,extra_index,now,transient=None):
 """Measure what can actually be displayed; never copy expiring provider data into core."""
 counts=Counter();ready=set();fields_by_id={}
 def fresh(v):return isinstance(v,dict) and extra.url_ok(v.get('source'),{'discogs.com','theaudiodb.com','fanart.tv','last.fm','qobuz.com','bandcamp.com','allmusic.com','rateyourmusic.com'}) and (not v.get('expires_at') or v['expires_at']>now)
 for a in catalog:
  aid=a['id'];c=entries.get(aid,{});present=set()
  records=[v for v in extra_index.get('albums',{}).get(aid,{}).values() if v.get('provider')!='discogs']+extra_index.get('manual',{}).get(aid,[])
  if transient and aid in transient:records.append(transient[aid])
  records=[v for v in records if fresh(v)]
  for k in ('label','duration','track_count','producers','studio','engineer','mixing','mastering'):
   if known(c.get('fields',{}).get(k)) or known(a.get(k)) or any(known(v.get('fields',{}).get(k)) for v in records):present.add(k)
  profiles=[p for p in (a.get('artist_profiles') or [])+(a.get('artist_fallback') or [])+c.get('profiles',[]) if isinstance(p,dict)]
  # Merge profiles by verified ID; an alternate provider can supply a missing bio.
  identities={extra.artist_id(p) for p in profiles if extra.artist_id(p)}
  def bio_for(id):
   return any(useful_bio(p) for p in profiles if extra.artist_id(p)==id) or any(fresh(v) and known(v.get('bio')) for v in extra_index.get('artists',{}).get(id,{}).values())
  if (identities and all(bio_for(id) for id in identities)) or (not identities and any(useful_bio(p) for p in profiles)):present.add('bio')
  if any(any(known(p.get(k)) for k in core.SOCIAL.values()) for p in profiles):present.add('socials')
  if c.get('digital_audio') or any(v.get('audio') for v in records):present.add('digital_audio')
  if set(ESSENTIAL)<=present:ready.add(aid)
  fields_by_id[aid]=present;counts.update(present)
 return dict(counts),ready,fields_by_id

def authorized_durable(catalog,cache):
 durable=load(cache/'extra-enrichment.json',{})
 allowed=set(extra.re.split(r'[,\s]+',os.environ.get('EXTRA_ENRICHMENT_PERMITTED_SOURCES','').lower()))
 keys={'discogs':'DISCOGS_TOKEN','fanart':'FANART_API_KEY','theaudiodb':'THEAUDIODB_API_KEY','lastfm':'LASTFM_API_KEY'}
 for kind in ('albums','artists'):
  durable[kind]={id:{p:v for p,v in rec.items() if p in allowed and os.environ.get(keys.get(p,'')) and p!='discogs'} for id,rec in durable.get(kind,{}).items()}
 durable['manual']=extra.manual_index(catalog,load(BASE/'scripts/extra_verified.json',[]))
 return durable

def review(pipeline,batches,budget,restart=False,publication=False):
 site,cache=pipeline.site,pipeline.cache;catalog=load(site/'data/catalog.json',[]);agenda=load(site/'data/agenda.json',{});byid={a['id']:a for a in catalog};path=cache/'metadata-review.json';old=load(path,{})
 state={} if restart or old.get('version')!=VERSION else {k:v for k,v in old.get('albums',{}).items() if k in byid and v.get('identity')==identity(byid[k])}
 seen=set();reports=[];now=int(time.time());deadline=time.monotonic()+55*60;requests=Counter();failures=Counter();legacy_requests=Counter();legacy_failures=Counter();legacy_count=0;no_artist=0;hits=Counter();transient={};mb_routes=Counter();mb_success=Counter();mb_failures=Counter();mb_retries=Counter();mb_recovered=Counter()
 for i in range(batches):
  if time.monotonic()>deadline:break
  ids=choose(catalog,agenda,state,pipeline.day,seen,budget,now,load(cache/'core-metadata.json',{}),field_migration=pipeline.apple_client is not None)
  if publication and i==0:
   urgent=[a['id'] for a in catalog if priority(a,agenda,pipeline.day)[0]<=1 and a['id'] not in seen]
   ids=list(dict.fromkeys(urgent+ids))[:budget]
  if not ids:break
  print(f'Review batch {i+1}/{batches}: {len(ids)} albums',flush=True)
  report=pipeline.run_batch(ids,restart=restart and i==0);reports.append(report);seen.update(ids)
  hits.update(report.get('extra',{}).get('hits',{}));mb_routes.update(report.get('mb_routes',{}));mb_success.update(report.get('mb_route_success',{}));mb_failures.update(report.get('mb_route_failures',{}));mb_retries.update(report.get('mb_retries',{}));mb_recovered.update(report.get('mb_recovered',{}))
  public_extra=load(site/'enrichment-extra/index.json',{})
  for album_id in ids:
   v=public_extra.get('albums',{}).get(album_id,{}).get('discogs')
   if v:transient[album_id]=v
  legacy_requests.update(report.get('legacy_requests',{}));legacy_failures.update(report.get('legacy_failures',{}));requests.update(report.get('core_requests',{}));requests.update(report.get('extra',{}).get('requests',{}));failures.update(report.get('core_failures',{}));failures.update(report.get('extra',{}).get('http_failures',{}));legacy_count+=report.get('legacy',{}).get('attempted',0);no_artist+=report.get('extra',{}).get('without_artist_id',0)
  entries=load(cache/'core-metadata.json',{});ex=report.get('extra',{});blocked=bool(report.get('core_blocked') or ex.get('blocked') or report.get('legacy',{}).get('blocked_hosts'));issues=bool(report.get('errors') or ex.get('failures') or report.get('core_failures') or blocked)
  actual_work=sum(report.get('apple',{}).get('requests',{}).values())+sum(report.get('core_requests',{}).values())+sum(ex.get('requests',{}).values())+report.get('legacy',{}).get('attempted',0)
  for id in ids:
   if not actual_work or id not in report.get('core_ids',[]) or id not in ex.get('attempted_ids',[]):continue # still pending, not silently counted
   r=entries.get(id,{});state[id]={'identity':identity(byid[id]),'checked':now,'direct_revision':2,'field_revision':1,'legacy_completed':id in report.get('legacy',{}).get('completed_ids',[]),'retry':bool(issues or r.get('errors') or not core.selection_ready(byid[id],r) or (pipeline.apple_client is None and id not in report.get('legacy',{}).get('completed_ids',[])))}
  save(path,{'version':VERSION,'albums':state})
  # If no independent source can do useful work, stop rather than churn through the catalogue.
  if not actual_work:break
 if publication and not reports:pipeline.run_batch([]) # materialise valid cache even when nothing is due
 entries=load(cache/'core-metadata.json',{});catalog=load(site/'data/catalog.json',catalog)
 durable=authorized_durable(catalog,cache)
 fields,ready,per_album=effective_coverage(catalog,entries,durable,now)
 if pipeline.apple_client is not None:
  for id,v in state.items():v['retry']=id not in ready
 live_fields,live_ready,_=effective_coverage(catalog,entries,durable,now,transient)
 apple_requests=Counter();apple_errors=Counter();apple_outcomes=Counter()
 for r in reports:
  apple_requests.update(r.get('apple',{}).get('requests',{}));apple_errors.update(r.get('apple',{}).get('errors',{}));apple_outcomes.update(r.get('apple',{}).get('outcomes',{}))
 summary={'apple_requests':dict(apple_requests),'apple_errors':dict(apple_errors),'apple_outcomes':dict(apple_outcomes),'total':len(catalog),'passed_pipeline':len(state),'pending_first_pass':len(catalog)-len(state),'retry':sum(bool(v.get('retry')) for v in state.values()),'selected_this_run':len(seen),'ready_core':sum(core.selection_ready(a,entries.get(a['id'],{})) for a in catalog),'artist_identity_known':sum(any(extra.artist_id(p) for p in (a.get('artist_profiles') or [])+(a.get('artist_fallback') or [])+entries.get(a['id'],{}).get('profiles',[]) if isinstance(p,dict)) for a in catalog),'artist_identity_from_lb':sum(any('api.listenbrainz.org' in p.get('identity_source','') for p in entries.get(a['id'],{}).get('profiles',[])) for a in catalog),'effective_fields_saved':fields,'missing_essential_saved':{k:len(catalog)-fields.get(k,0) for k in ESSENTIAL},'selected_essential_saved':{k:sum(k in per_album.get(id,set()) for id in seen) for k in ESSENTIAL},'effective_fields_with_temporary_discogs':live_fields,'effective_ready_saved':len(ready),'effective_ready_with_temporary_discogs':len(live_ready),'provider_hits_this_run':dict(hits),'legacy_attempted':legacy_count,'legacy_requests':dict(legacy_requests),'legacy_failures':dict(legacy_failures),'without_artist_id_in_batches':no_artist,'core_and_extra_requests':dict(requests),'failures':dict(failures),'mb_routes':dict(mb_routes),'mb_route_success':dict(mb_success),'mb_route_failures':dict(mb_failures),'mb_retries':dict(mb_retries),'mb_recovered':dict(mb_recovered),'last_batch':reports[-1] if reports else {}}
 save(path,{'version':VERSION,'albums':state});print('Metadata review health:',json.dumps(summary,ensure_ascii=False),flush=True)
 if os.getenv('GITHUB_STEP_SUMMARY'):
  with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
   f.write('\n## Revisão pelo pipeline comum\n\n')
   for k,label in [('apple_requests','iTunes — pedidos'),('apple_errors','iTunes — falhas'),('apple_outcomes','iTunes — resultados'),('total','Catálogo'),('passed_pipeline','Passaram pelas etapas core e complementares (não significa sucesso)'),('pending_first_pass','Pendentes de primeira passagem'),('retry','Passagens a rever (falhas ou dados essenciais incompletos)'),('selected_this_run','Selecionados nesta execução'),('ready_core','Fichas essenciais completas (core)'),('effective_ready_saved','Fichas essenciais completas (catálogo + core + cache complementar válida)'),('effective_ready_with_temporary_discogs','Fichas essenciais completas incluindo Discogs temporário desta execução'),('effective_fields_saved','Cobertura por campo (dados guardados)'),('missing_essential_saved','Álbuns sem cada campo essencial (catálogo completo)'),('selected_essential_saved','Cobertura essencial nos álbuns selecionados nesta execução'),('effective_fields_with_temporary_discogs','Cobertura por campo incluindo Discogs temporário'),('provider_hits_this_run','Resultados úteis por fornecedor nesta execução'),('artist_identity_known','Álbuns com ID de artista conhecido (catálogo completo)'),('artist_identity_from_lb','Álbuns com identificação recuperada via ListenBrainz (cache acumulada)'),('legacy_attempted','Tentativas do enriquecimento original'),('legacy_requests','Pedidos do enriquecimento original por host'),('legacy_failures','Falhas do enriquecimento original'),('without_artist_id_in_batches','Fichas sem ID de artista nas etapas complementares'),('core_and_extra_requests','Pedidos core + complementares por fornecedor'),('failures','Falhas core + complementares'),('mb_routes','MusicBrainz — pedidos por operação'),('mb_route_success','MusicBrainz — respostas bem-sucedidas por operação'),('mb_route_failures','MusicBrainz — falhas por operação'),('mb_retries','MusicBrainz — novas tentativas'),('mb_recovered','MusicBrainz — recuperações após erro')]:f.write(f'- {label}: {summary[k]}\n')
   last=summary['last_batch'];f.write(f"- Fontes complementares ativas: {last.get('extra',{}).get('enabled',[])}\n- Fontes suspensas: {last.get('core_blocked',{})}; {last.get('extra',{}).get('blocked',[])}\n- Erros de etapas: {last.get('errors',{})}\n")
 return summary

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--review',action='store_true');p.add_argument('--batches',type=int,default=4);p.add_argument('--budget',type=int,default=24);p.add_argument('--restart-refresh',action='store_true');a=p.parse_args()
 if not 1<=a.batches<=8 or not 1<=a.budget<=24:p.error('batches 1–8, budget 1–24')
 pipeline=Pipeline(BASE/'site',BASE/'.needle-cache')
 if a.review:review(pipeline,a.batches,a.budget,a.restart_refresh)
 else:
  failure=load(pipeline.site/'data/discovery-health.json',{}).get('mb_collection_block') or {}
  if failure.get('at') and 0<=time.time()-failure['at']<3600:
   scope='musicbrainz.org:'+failure['operation'] if failure.get('operation') in ('search','browse','lookup') and failure.get('status')==503 and not failure.get('retry_after') else 'musicbrainz.org'
   pipeline.core_client.blocked.add(scope);pipeline.core_client.block_reasons[scope]='Collection: '+str(failure.get('status'))
  if a.restart_refresh:save(pipeline.cache/'metadata-review.json',{'version':VERSION,'albums':{}})
  review(pipeline,1,a.budget,a.restart_refresh,publication=True)
