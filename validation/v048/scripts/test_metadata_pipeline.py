import json, tempfile, unittest, os
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import core_metadata as core, extra_enrichment as extra, metadata_pipeline as pipe
from test_core_metadata import Fake as CoreFake, ALBUM, G, A
from test_extra_enrichment import Fake as ExtraFake, A as EXTRA_ALBUM

class MBUnavailable(CoreFake):
 def __init__(self):
  super().__init__();self.blocked={'musicbrainz.org'};self.block_reasons={'musicbrainz.org':'HTTP 503'};self.stats=Counter();self.errors=Counter()
 def mb(self,*a,**kw):raise RuntimeError('MusicBrainz suspended')
 def get(self,url,payload=None):
  self.stats[core.host(url)]+=1
  return super().get(url,payload)

class LegacyClient:
 def __init__(self):self.blocked={'musicbrainz.org'};self.stage_requests=Counter()
class Legacy:
 SourceClient=LegacyClient
 def __init__(self):self.calls=[]
 def enrich_queue(self,catalog,agenda,day,client,budget,target_ids):
  self.calls.append(target_ids);return {'attempted':0,'completed_ids':[],'blocked_hosts':['musicbrainz.org']}
class Extras(ExtraFake):
 def __init__(self):super().__init__();self.blocked=set()

class PipelineTests(unittest.TestCase):
 def test_known_ids_allow_listenbrainz_and_wikimedia_when_mb_is_down(self):
  a={**ALBUM,'mbid':G,'artist_profiles':[{'name':ALBUM['artist'],'source':core.mb_url('artist',A),'wikidata':'https://www.wikidata.org/wiki/Q123'}]}
  c=MBUnavailable();r=core.enrich(c,a,{},{});self.assertEqual(r['listenbrainz']['listeners'],5);self.assertEqual(r['profiles'][0]['bio'],'Biography fixture.');self.assertNotIn('musicbrainz.org',c.stats)
 def test_review_calls_all_stages_on_same_existing_albums_and_persists(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);site=root/'site';cache=root/'cache';a=EXTRA_ALBUM;core.save(site/'data/catalog.json',[a]);core.save(site/'data/agenda.json',{'2024-01-01':{'id':a['id']}});before=(site/'data/agenda.json').read_bytes();legacy=Legacy();c=MBUnavailable();e=Extras();p=pipe.Pipeline(site,cache,legacy,c,e)
   env={'EXTRA_ENRICHMENT_PERMITTED_SOURCES':'discogs,fanart,theaudiodb','DISCOGS_TOKEN':'x','FANART_API_KEY':'x','THEAUDIODB_API_KEY':'x'}
   with patch.dict(os.environ,env,clear=True):
    report=pipe.review(p,4,24)
    self.assertEqual(report['passed_pipeline'],1);self.assertEqual(report['retry'],1);self.assertEqual(legacy.calls,[{a['id']}]);self.assertEqual({name for name,url in e.calls},{'discogs','fanart','theaudiodb'});self.assertTrue(any('listenbrainz' in str(x) for x in c.calls));self.assertEqual((site/'data/agenda.json').read_bytes(),before)
    self.assertNotIn('discogs',core.load(cache/'extra-enrichment.json',{})['albums'][a['id']] if a['id'] in core.load(cache/'extra-enrichment.json',{})['albums'] else {});self.assertIn('fanart',core.load(cache/'extra-enrichment.json',{})['artists'][a['artist_profiles'][0]['source'].split('/')[-1]])
    self.assertEqual(pipe.review(p,4,24)['selected_this_run'],0)
    # The daily publication uses the identical orchestration and the extra cache; no review-only path.
    e.calls.clear();p.run_batch();self.assertIsNone(legacy.calls[-1]);self.assertIn('discogs',{name for name,url in e.calls})
 def test_workflows_share_entry_point_and_credentials(self):
  root=Path(__file__).resolve().parents[1]/'.github/workflows';daily=(root/'needle.yml').read_text();review=(root/'catalog-review.yml').read_text()
  for s in (daily,review):
   self.assertIn('scripts/metadata_pipeline.py',s);self.assertNotIn('python -u scripts/core_metadata.py',s);self.assertNotIn('python -u scripts/extra_enrichment.py',s)
   for env in ['DISCOGS_TOKEN','THEAUDIODB_API_KEY','FANART_API_KEY','LISTENBRAINZ_TOKEN','QOBUZ_APP_ID','EXTRA_ENRICHMENT_PERMITTED_SOURCES']:self.assertIn(env+':',s)
   self.assertNotIn('\n  push:',s);self.assertIn('path: .needle-cache/core-metadata.json',s);self.assertIn('path: .needle-cache/extra-enrichment.json',s)
if __name__=='__main__':unittest.main()
