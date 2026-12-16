import tempfile,unittest,os
from pathlib import Path
from unittest.mock import patch
import core_metadata as m
from test_core_metadata import ALBUM
from test_catalog_refresh import identified

class BatchTests(unittest.TestCase):
 def run_scenario(self,blocked,expected):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);site=root/'site';cache=root/'core-metadata.json';summary=root/'summary.md'
   albums=[{**ALBUM,'title':f'Title {i}','id':f'a{i}'} for i in range(5)]
   m.save(site/'data/catalog.json',albums);m.save(site/'data/agenda.json',{});original=(site/'data/catalog.json').read_bytes();seen=[]
   def enrich(c,a,seed,previous):
    seen.append(a['id']);c.stats['api.listenbrainz.org' if 'musicbrainz.org' in c.blocked else 'musicbrainz.org']+=1
    if len(seen)==1:
     c.blocked.add(blocked);c.block_reasons[blocked]='HTTP 503';c.errors[blocked+':503']+=1
    return {**identified(a),'errors':[]}
   with patch.object(m,'enrich',enrich),patch.dict(os.environ,{'GITHUB_STEP_SUMMARY':str(summary)}):
    report=m.review_batches(site,cache,2,4,client=m.Client())
   self.assertEqual(len(seen),expected);self.assertEqual(len(set(seen)),expected);self.assertEqual(report['pending'],5-expected);self.assertEqual(report['attempted_this_run'],expected);self.assertEqual(report['provider_failures'][blocked+':503'],1);self.assertEqual(report['block_reasons'][blocked],'HTTP 503');self.assertEqual(original,(site/'data/catalog.json').read_bytes());self.assertEqual(len(m.load(cache,{})),expected);self.assertIn(blocked,summary.read_text())
 def test_optional_source_failure_does_not_stop_remaining_batches(self):self.run_scenario('api.listenbrainz.org',5)
 def test_musicbrainz_suspension_does_not_stop_other_sources(self):self.run_scenario('musicbrainz.org',5)
 def test_suspended_provider_no_new_request(self):
  c=m.Client();c.blocked.add('api.listenbrainz.org');c.block_reasons['api.listenbrainz.org']='HTTP 429'
  with self.assertRaisesRegex(RuntimeError,'HTTP 429'):c.get('https://api.listenbrainz.org/1/example')
  self.assertFalse(c.stats)
if __name__=='__main__':unittest.main()
