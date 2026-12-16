"""Run the rebuilt pipeline against an isolated copy of the audit sample.
Never writes the real catalogue, uploads data, changes caches or publishes Pages.
Reports only field coverage, factual counts, diagnostics and source hosts.
"""
import argparse, copy, json, os, tempfile, time
from pathlib import Path
from urllib.parse import urlparse
from collections import Counter
import core_metadata as core
import extra_enrichment as extra
import metadata_pipeline as pipe
import field_metadata as field
import discovery

SAMPLE=[('Lex Walton','ULTIMATE LOVE FOREVER','2026-08-26','9ee2c3f0-cc27-40ed-bb62-40c23732adc0'),('Miles Davis','Kind of Blue','1959','8e8a594f-2175-38c7-a871-abb68ec363e7'),('The Beatles','Abbey Road','1969','9162580e-5df4-32de-80cc-f45a8d8a9b1d'),('DIIV','ZIRP!',None,None),('Hovvdy','Hovvdy',None,None),('L’Rain','fata morgana',None,None)]

def sample(catalog):
    out=[];missing=[]
    for i,(artist,title,date,gid) in enumerate(SAMPLE):
        matches=[a for a in catalog if extra.normal(a.get('artist'))==extra.normal(artist) and extra.normal(a.get('title'))==extra.normal(title)]
        if len(matches)==1:
            a=matches[0];date=a.get('date') or date;gid=a.get('mbid') or a.get('release_group_mbid') or gid
        elif len(matches)>1:
            missing.append(artist+' — '+title+' (ambiguous catalogue identity)');continue
        if not date:
            missing.append(artist+' — '+title+' (not in catalogue)');continue
        row={'id':f'audit-{i+1}','artist':artist,'title':title,'date':date,'type':'Estúdio','kind':'classic'}
        if core.valid_id(gid):row['mbid']=gid
        # Only known identity and dates, never copy enrichment or prior values.
        out.append(row)
    return out,missing

def run_case(rows,without_mb):
    with tempfile.TemporaryDirectory(prefix='needle-acceptance-') as d:
        site=Path(d)/'site';cache=Path(d)/'cache';extra.save(site/'data/catalog.json',rows);extra.save(site/'data/agenda.json',{})
        initial=(site/'data/agenda.json').read_bytes();p=pipe.Pipeline(site,cache)
        if without_mb:
            p.core_client.blocked.add('musicbrainz.org');p.core_client.block_reasons['musicbrainz.org']='disabled for acceptance test';p.legacy_client.blocked.add('musicbrainz.org')
        result=p.run_batch([a['id'] for a in rows]);entries=extra.load(cache/'core-metadata.json',{})

        assert (site/'data/agenda.json').read_bytes()==initial
        final=extra.load(site/'data/catalog.json',[])
        assert [(a['id'],a['artist'],a['title'],a['date']) for a in final]==[(a['id'],a['artist'],a['title'],a['date']) for a in rows]
        durable=pipe.authorized_durable(final,cache)
        counts,ready,coverage=pipe.effective_coverage(final,entries,durable,int(time.time()))
        if without_mb:assert sum(result.get('mb_routes',{}).values())==0,'Unexpected MusicBrainz request'
        tmp=extra.load(site/'enrichment-extra/index.json',{});transient={a['id']:tmp.get('albums',{}).get(a['id'],{}).get('discogs') for a in rows};transient={k:v for k,v in transient.items() if v}
        live_counts,live_ready,_=pipe.effective_coverage(final,entries,durable,int(time.time()),transient)
        return result,entries,counts,ready,coverage,live_counts,live_ready

def main():
    p=argparse.ArgumentParser();p.add_argument('--catalog',type=Path,required=True);args=p.parse_args();rows,missing=sample(extra.load(args.catalog,[]))
    if not rows:raise RuntimeError('No verified audit identities')
    lines=['## needle. — aceitação v0.4.8 (sem publicação)','',f'Amostra: {len(rows)} álbuns; sem alteração do catálogo real, agenda ou caches.','Não se considera HTTP 200 como prova de dados completos. A fonte Apple só é aceite com edição e faixas verificadas.','']
    if missing:lines+=['Não testados: '+', '.join(missing),'']
    errors=[]
    for disabled in (True,False):
        result,entries,counts,ready,coverage,live_counts,live_ready=run_case(copy.deepcopy(rows),disabled)
        if result.get('errors'):errors.append(result['errors'])
        lines += ['### '+('MusicBrainz desativado' if disabled else 'Pipeline completo'),'','| Álbum | Faixas | Duração | Editora | Biografia | Redes sociais | Origem da duração |','|---|---:|---|---|---|---|---|']
        for a in rows:
            aid=a['id'];r=entries.get(aid,{});f=r.get('fields',{});c=coverage.get(aid,set());src=urlparse(r.get('sources',{}).get('duration','')).hostname or '—'
            cells=[a['artist']+' — '+a['title'],f.get('track_count','sim' if 'track_count' in c else '—'),f.get('duration','sim' if 'duration' in c else '—'),'sim' if 'label' in c else '—','sim' if 'bio' in c else '—','sim' if 'socials' in c else '—',src]
            lines.append('| '+' | '.join(str(x).replace('|','/') for x in cells)+' |')
        lines += ['',f'- Fichas essenciais completas: {len(ready)}/{len(rows)}',f'- Fichas incluindo Discogs temporário: {len(live_ready)}/{len(rows)}',f'- Cobertura persistível: {counts}',f'- Cobertura incluindo Discogs temporário: {live_counts}',f'- iTunes: {result.get("apple",{})}',f'- MusicBrainz por operação: {result.get("mb_routes",{})}; falhas: {result.get("mb_route_failures",{})}',f'- Outros pedidos: {result.get("core_requests",{})}; {result.get("extra",{}).get("requests",{})}',f'- Falhas: {result.get("core_failures",{})}; {result.get("extra",{}).get("http_failures",{})}',f'- Resultados complementares úteis: {result.get("extra",{}).get("hits",{})}',f'- Erros de etapas: {result.get("errors",{})}','']
    lines += ['### Feeds editoriais','', '| Fonte | Entradas | Candidatos | Identificados | Identificação adicional Apple | Sem classificação explícita | Erro |','|---|---:|---:|---:|---:|---:|---|']
    client=discovery.SourceClient();apple=field.AppleClient();apple.deadline=time.monotonic()+80
    for label,url in discovery.FEEDS.items():
        try:
            stats={};parsed=discovery.parse_feed(client.fetch(url),label,stats);resolved=0
            for a in [a for a in parsed if not a.get('artist')][:3]:
                try:resolved+=bool(discovery.resolve_editorial_identity(a,apple).get('artist'))
                except RuntimeError:break
            lines.append(f'| {label} | {stats.get("entries",0)} | {len(parsed)} | {stats.get("identified",0)} | {resolved} | {stats.get("rating_missing",0)} | — |')
        except Exception as e:lines.append(f'| {label} | — | — | — | — | — | {type(e).__name__} |')
    lines += ['','Os dados manuais previamente verificados (incluindo Lex Walton) podem contribuir para a cobertura; não equivalem a novos resultados das APIs.','Resultados de diagnóstico, não uma aprovação automática. Os candidatos RSS ainda exigem confirmação de tipo e data original antes da entrada no catálogo.']
    text='\n'.join(lines)+'\n';print(text,flush=True)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:f.write(text)
    if errors:raise SystemExit('Pipeline stage errors — see summary')
if __name__=='__main__':main()
