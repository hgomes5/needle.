"""One album/artist enrichment pipeline for publication and catalogue review.
Review targets existing IDs only, never runs discovery or changes the agenda.
The provider-specific clients retain independent request budgets and circuits.
"""
import argparse, datetime as dt, json, os, time
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo
import core_metadata as core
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

def choose(catalog,agenda,state,day,seen,budget,now):
 def order(a):
  v=state.get(a['id'],{});p,age=priority(a,agenda,day)
  return (0 if p<=1 else 1, bool(v),p,int(v.get('checked',0)),age,a['id'])
 return [a['id'] for a in sorted((a for a in catalog if a['id'] not in seen and (a['id'] not in state or state[a['id']].get('retry') and now-state[a['id']].get('checked',0)>=12*3600)),key=order)[:budget]]

class Pipeline:
 def __init__(self,site,cache,legacy=None,core_client=None,extra_client=None):
  self.site=site;self.cache=cache;self.day=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date()
  # Deferred import keeps the module testable against the exact stage interfaces.
  if legacy is None:
   import update as legacy
  self.legacy=legacy;self.legacy.ROOT=site/'data';self.legacy_client=legacy.SourceClient()
  self.core_client=core_client or core.Client();self.extra_client=extra_client or extra.Client()
 def run_batch(self,ids=None,restart=False):
  catalog=load(self.site/'data/catalog.json',[]);agenda=load(self.site/'data/agenda.json',{})
  selected=set(ids) if ids is not None else None;size=len(ids) if ids is not None else None
  report={'errors':{},'core_ids':[],'extra':{},'legacy':{}}
  # Same original enrichment, including credits and linked editorial sources.
  # Carry a MusicBrainz circuit forward, but never block unrelated sources.
  if 'musicbrainz.org' in self.core_client.blocked:self.legacy_client.blocked.add('musicbrainz.org')
  previous=load(self.site/'data/discovery-health.json',{})
  if ids is None and previous.get('date')==self.day.isoformat() and 'musicbrainz.org' in previous.get('blocked_hosts',[]):self.legacy_client.blocked.add('musicbrainz.org')
  # A single conservative MusicBrainz interval across the two client implementations.
  if hasattr(self.legacy_client,'last') and hasattr(self.core_client,'last'):
   self.legacy_client.last=max(self.legacy_client.last,self.core_client.last.get('musicbrainz.org',0))
  self.legacy_client.stage_requests['enrichment']=0
  legacy_before=Counter(getattr(self.legacy_client,'requests',{}));legacy_failures_before=Counter(getattr(self.legacy_client,'failures',{}))
  try:
   report['legacy']=self.legacy.enrich_queue(catalog,agenda,self.day,self.legacy_client,budget=size if size is not None else 10,target_ids=selected) or {}
  except Exception as e:report['errors']['legacy']=type(e).__name__;print('::warning::Legacy enrichment:',type(e).__name__,flush=True)
  report['legacy_requests']=dict(Counter(getattr(self.legacy_client,'requests',{}))-legacy_before);report['legacy_failures']=dict(Counter(getattr(self.legacy_client,'failures',{}))-legacy_failures_before)
  if 'musicbrainz.org' in self.legacy_client.blocked:
   self.core_client.blocked.add('musicbrainz.org');self.core_client.block_reasons.setdefault('musicbrainz.org','Suspended by original enrichment/collection')
  # Same current core enrichment; continue Wiki, ListenBrainz and Qobuz on known IDs.
  if hasattr(self.legacy_client,'last') and hasattr(self.core_client,'last'):
   self.core_client.last['musicbrainz.org']=max(self.core_client.last.get('musicbrainz.org',0),self.legacy_client.last)
  self.core_client.deadline=time.monotonic()+390;self.core_client.stats=Counter();self.core_client.errors=Counter();visited=set()
  try:
   core.build(self.site,self.cache/'core-metadata.json',size if size is not None else 24,self.core_client,restart_refresh=restart,seen=visited,summarize=False,target_ids=selected)
  except Exception as e:report['errors']['core']=type(e).__name__;print('::warning::Core enrichment:',type(e).__name__,flush=True)
  report['core_ids']=sorted(visited);report['core_requests']=dict(self.core_client.stats);report['core_failures']=dict(self.core_client.errors);report['core_blocked']=dict(self.core_client.block_reasons)
  # Same authorized supplementary providers with the SAME target list during review.
  # Their circuit is independent. A failed core never prevents this stage.
  self.extra_client.deadline=time.monotonic()+210;self.extra_client.stats=Counter();self.extra_client.errors=Counter()
  try:extra.build(self.site,self.cache/'extra-enrichment.json',size if size is not None else 10,self.extra_client,target_ids=selected,diagnostics=report['extra'])
  except Exception as e:report['errors']['extra']=type(e).__name__;print('::warning::Supplementary enrichment:',type(e).__name__,flush=True)
  print('Metadata pipeline batch:',json.dumps(report,ensure_ascii=False),flush=True);return report

def review(pipeline,batches,budget,restart=False):
 site,cache=pipeline.site,pipeline.cache;catalog=load(site/'data/catalog.json',[]);agenda=load(site/'data/agenda.json',{});byid={a['id']:a for a in catalog};path=cache/'metadata-review.json';old=load(path,{})
 state={} if restart or old.get('version')!=VERSION else {k:v for k,v in old.get('albums',{}).items() if k in byid and v.get('identity')==identity(byid[k])}
 seen=set();reports=[];now=int(time.time());deadline=time.monotonic()+55*60;requests=Counter();failures=Counter();legacy_requests=Counter();legacy_failures=Counter();legacy_count=0;no_artist=0
 for i in range(batches):
  if time.monotonic()>deadline:break
  ids=choose(catalog,agenda,state,pipeline.day,seen,budget,now)
  if not ids:break
  print(f'Review batch {i+1}/{batches}: {len(ids)} albums',flush=True)
  report=pipeline.run_batch(ids,restart=restart and i==0);reports.append(report);seen.update(ids)
  legacy_requests.update(report.get('legacy_requests',{}));legacy_failures.update(report.get('legacy_failures',{}));requests.update(report.get('core_requests',{}));requests.update(report.get('extra',{}).get('requests',{}));failures.update(report.get('core_failures',{}));failures.update(report.get('extra',{}).get('http_failures',{}));legacy_count+=report.get('legacy',{}).get('attempted',0);no_artist+=report.get('extra',{}).get('without_artist_id',0)
  entries=load(cache/'core-metadata.json',{});ex=report.get('extra',{});blocked=bool(report.get('core_blocked') or ex.get('blocked') or report.get('legacy',{}).get('blocked_hosts'));issues=bool(report.get('errors') or ex.get('failures') or report.get('core_failures') or blocked)
  actual_work=sum(report.get('core_requests',{}).values())+sum(ex.get('requests',{}).values())+report.get('legacy',{}).get('attempted',0)
  for id in ids:
   if not actual_work or id not in report.get('core_ids',[]) or id not in ex.get('attempted_ids',[]):continue # still pending, not silently counted
   r=entries.get(id,{});state[id]={'identity':identity(byid[id]),'checked':now,'legacy_completed':id in report.get('legacy',{}).get('completed_ids',[]),'retry':bool(issues or r.get('errors') or not core.selection_ready(byid[id],r) or id not in report.get('legacy',{}).get('completed_ids',[]))}
  save(path,{'version':VERSION,'albums':state})
  # If no independent source can do useful work, stop rather than churn through the catalogue.
  if not actual_work:break
 entries=load(cache/'core-metadata.json',{});summary={'total':len(catalog),'passed_pipeline':len(state),'pending_first_pass':len(catalog)-len(state),'retry':sum(bool(v.get('retry')) for v in state.values()),'selected_this_run':len(seen),'ready_core':sum(core.selection_ready(a,entries.get(a['id'],{})) for a in catalog),'artist_identity_known':sum(any(extra.artist_id(p) for p in (a.get('artist_profiles') or [])+(a.get('artist_fallback') or [])+entries.get(a['id'],{}).get('profiles',[]) if isinstance(p,dict)) for a in catalog),'artist_identity_from_lb':sum(any('api.listenbrainz.org' in p.get('identity_source','') for p in entries.get(a['id'],{}).get('profiles',[])) for a in catalog),'legacy_attempted':legacy_count,'legacy_requests':dict(legacy_requests),'legacy_failures':dict(legacy_failures),'without_artist_id_in_batches':no_artist,'core_and_extra_requests':dict(requests),'failures':dict(failures),'last_batch':reports[-1] if reports else {}}
 save(path,{'version':VERSION,'albums':state});print('Metadata review health:',json.dumps(summary,ensure_ascii=False),flush=True)
 if os.getenv('GITHUB_STEP_SUMMARY'):
  with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
   f.write('\n## Revisão pelo pipeline comum\n\n')
   for k,label in [('total','Catálogo'),('passed_pipeline','Passaram pelas etapas core e complementares (não significa sucesso)'),('pending_first_pass','Pendentes de primeira passagem'),('retry','Passagens a rever (falhas ou dados essenciais incompletos)'),('selected_this_run','Selecionados nesta execução'),('ready_core','Fichas essenciais completas (core)'),('artist_identity_known','Álbuns com ID de artista conhecido (catálogo completo)'),('artist_identity_from_lb','Álbuns com identificação recuperada via ListenBrainz (cache acumulada)'),('legacy_attempted','Tentativas do enriquecimento original'),('legacy_requests','Pedidos do enriquecimento original por host'),('legacy_failures','Falhas do enriquecimento original'),('without_artist_id_in_batches','Fichas sem ID de artista nas etapas complementares'),('core_and_extra_requests','Pedidos core + complementares por fornecedor'),('failures','Falhas core + complementares')]:f.write(f'- {label}: {summary[k]}\n')
   last=summary['last_batch'];f.write(f"- Fontes complementares ativas: {last.get('extra',{}).get('enabled',[])}\n- Fontes suspensas: {last.get('core_blocked',{})}; {last.get('extra',{}).get('blocked',[])}\n- Erros de etapas: {last.get('errors',{})}\n")
 return summary

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--review',action='store_true');p.add_argument('--batches',type=int,default=4);p.add_argument('--budget',type=int,default=24);p.add_argument('--restart-refresh',action='store_true');a=p.parse_args()
 if not 1<=a.batches<=8 or not 1<=a.budget<=24:p.error('batches 1–8, budget 1–24')
 pipeline=Pipeline(BASE/'site',BASE/'.needle-cache')
 if a.review:review(pipeline,a.batches,a.budget,a.restart_refresh)
 else:
  if a.restart_refresh:save(pipeline.cache/'metadata-review.json',{'version':VERSION,'albums':{}})
  pipeline.run_batch(restart=a.restart_refresh)
