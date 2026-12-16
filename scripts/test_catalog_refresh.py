import datetime as dt, json, tempfile, unittest, ast, random, re, calendar, unicodedata
from pathlib import Path
from unittest.mock import patch
import core_metadata as m
from test_core_metadata import Fake, ALBUM, G

NOW=int(dt.datetime(2026,12,16,12,tzinfo=dt.timezone.utc).timestamp())

def identified(a):
 return {'identity':[m.normal(a['artist']),m.normal(a['title']),a['date'][:4]],'checked':NOW,'audio_schema':1,'group':G,'fields':{'label':'Test','duration':'40:00','track_count':'10'},'profiles':[{'bio':'Biography'}],'listenbrainz':{'tags':['rock']}}

class ReviewTests(unittest.TestCase):
 def test_migration_prioritises_today_and_does_not_starve_other_albums(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);site=p/'site';catalog=[{**ALBUM,'id':i,'title':i} for i in ('a-today','b-past','c-genre')];agenda={'2026-12-16':{'id':'a-today'},'2026-12-15':{'id':'b-past'}};m.save(site/'data/catalog.json',catalog);m.save(site/'data/agenda.json',agenda);cache=p/'cache.json';m.save(cache,{a['id']:identified(a) for a in catalog});original=(site/'data/catalog.json').read_bytes(),(site/'data/agenda.json').read_bytes();seen=[]
   def enrich(c,a,seed,previous):seen.append(a['id']);return {**previous,'errors':[]}
   with patch.object(m,'enrich',enrich):
    for _ in range(3):m.build(site,cache,1,Fake(),now=NOW,seeds=[])
   self.assertEqual(seen,['a-today','b-past','c-genre']);self.assertEqual(m.load(cache.with_name('core-refresh-health.json'),{})['pending'],0);self.assertEqual(original,((site/'data/catalog.json').read_bytes(),(site/'data/agenda.json').read_bytes()));self.assertTrue(all(x['selection_ready'] for x in m.load(site/'core-metadata/index.json',{}).values()))
   with patch.object(m,'enrich',enrich):m.build(site,cache,0,Fake(),now=NOW,seeds=[],restart_refresh=True)
   self.assertEqual(m.load(cache.with_name('core-refresh-health.json'),{})['pending'],3);self.assertEqual(m.load(cache,{})['a-today']['fields']['label'],'Test')
 def test_readiness_requires_identified_edition_and_bio(self):
  a=ALBUM;v=identified(a);self.assertFalse(m.selection_ready(a,v));v['refresh_revision']=m.REFRESH_REVISION;self.assertTrue(m.selection_ready(a,v));v['profiles']=[{}];self.assertFalse(m.selection_ready(a,v))
 def test_future_agenda_prefers_ready_without_rewriting_existing_dates(self):
  # Execute the actual scheduling and date functions, without importing unrelated provider modules.
  root=Path(__file__).parent;ns={'dt':dt,'random':random,'re':re,'calendar':calendar,'unicodedata':unicodedata}
  for filename,names in [('discovery.py',{'norm','cutoff','date_bounds','kind_for'}),('update.py',{'eligible','schedule'})]:
   tree=ast.parse((root/filename).read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),filename,'exec'),ns)
  day=dt.date(2026,12,16);albums=[];cache={}
  for kind,date in [('recent','2026-10-01'),('classic','2000-01-01')]:
   for i in range(4):
    a={'id':kind+str(i),'artist':'Test','title':kind+str(i),'date':date};albums.append(a)
    if i>=1:cache[a['id']]={**identified(a),'refresh_revision':m.REFRESH_REVISION}
  original={'2026-12-16':{'id':'recent0','kind':'recent'}};new=ns['schedule'](albums,dict(original),day,metadata=cache)
  self.assertEqual(new['2026-12-16'],original['2026-12-16']);self.assertEqual(len(new),3);self.assertEqual(len({x['id'] for x in new.values()}),3);self.assertTrue(all(v['id'] in cache for k,v in new.items() if k!='2026-12-16'))
  self.assertEqual(len(ns['schedule'](albums,dict(original),day,metadata={})),3)
if __name__=='__main__':unittest.main()
