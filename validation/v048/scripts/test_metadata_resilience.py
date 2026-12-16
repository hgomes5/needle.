import unittest
from unittest.mock import patch
from urllib.parse import urlparse
import core_metadata as core
from test_direct_metadata import Opener
from test_core_metadata import ALBUM,G,A

class Flaky(Opener):
 def open(self,request,timeout):
  try:return super().open(request,timeout)
  finally:self.fail.pop(core.mb_route(request.full_url),None)

class ResilienceTests(unittest.TestCase):
 def test_lookup_recovers_and_essential_fields(self):
  c=core.Client();o=Flaky({'lookup':(503,False)})
  with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep') as sleep:
   v=core.enrich(c,{**ALBUM,'mbid':G},{},{})
  self.assertEqual(v['fields']['duration'],'4:18');self.assertEqual(v['fields']['track_count'],'2');self.assertEqual(v['fields']['label'],'Sub Pop Records')
  self.assertEqual(c.mb_retries['lookup'],1);self.assertEqual(c.mb_recovered['lookup'],1);self.assertFalse(c.blocked);sleep.assert_any_call(12)
 def test_persistent_lookup_does_not_suspend_browse(self):
  c=core.Client();o=Opener({'lookup':(503,False)})
  with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep'):
   with self.assertRaises(RuntimeError):c.mb('release-group',G)
   with self.assertRaises(RuntimeError):c.mb('artist',A)
   self.assertTrue(c.mb('release',**{'release-group':G})['releases'])
  self.assertEqual(c.mb_requests['lookup'],2);self.assertIn('musicbrainz.org:lookup',c.blocked);self.assertNotIn('musicbrainz.org',c.blocked)
 def test_retry_budget(self):
  c=core.Client();c.mb_retries['lookup']=3;o=Opener({'lookup':(503,False)})
  with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep'):
   with self.assertRaises(RuntimeError):c.mb('release-group',G)
  self.assertEqual(len(o.calls),1);self.assertEqual(c.mb_retries['lookup'],3)
 def test_deadline_prevents_retry(self):
  c=core.Client();c.deadline=core.time.monotonic()+5;o=Opener({'lookup':(503,False)})
  with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep'):
   with self.assertRaises(RuntimeError):c.mb('release-group',G)
  self.assertEqual(len(o.calls),1);self.assertFalse(c.mb_retries)
 def test_persistent_retry_after_suspends_globally(self):
  c=core.Client();o=Opener({'lookup':(503,True)})
  with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep'):
   with self.assertRaises(RuntimeError):c.mb('release-group',G)
   with self.assertRaises(RuntimeError):c.mb('release',**{'release-group':G})
  self.assertEqual(len(o.calls),2);self.assertIn('musicbrainz.org',c.blocked)
if __name__=='__main__':unittest.main()
