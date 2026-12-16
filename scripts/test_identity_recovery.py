import json, tempfile, unittest
from pathlib import Path
from urllib.parse import parse_qs,urlparse
from unittest.mock import patch
import core_metadata as core
import extra_enrichment as extra
import metadata_pipeline as pipe
from test_metadata_pipeline import MBUnavailable, Legacy, Extras
from test_extra_enrichment import A as BAND, AID, GID
from test_core_metadata import ALBUM,G,A

class CachedBrainz(MBUnavailable):
 def __init__(self,album=ALBUM,gid=G,aid=A,wrong=None):
  super().__init__();self.album=album;self.gid=gid;self.aid=aid;self.wrong=wrong
 def get(self,url,payload=None):
  if 'metadata/release_group/' in url:
   self.stats['api.listenbrainz.org']+=1
   self.calls.append((url,payload))
   name=self.album['artist'];title=self.album['title'];date=self.album['date']
   return {self.gid:{'artist':{'name':name if self.wrong!='artist' else 'Other','artists':[{'artist_mbid':self.aid,'name':name,'join_phrase':'','rels':{'wikidata':'https://www.wikidata.org/wiki/Q123','social network':'https://www.instagram.com/example/'}}]},'release_group':{'name':title if self.wrong!='title' else 'Other','date':date if self.wrong!='year' else '1901'},'tag':{'release_group':[]}}}
  return super().get(url,payload)

class RecoveryTests(unittest.TestCase):
 def test_no_artist_profile_needed_when_group_known(self):
  c=CachedBrainz();r=core.enrich(c,{**ALBUM,'mbid':G},{},{})
  self.assertEqual(r['profiles'][0]['source'],core.mb_url('artist',A))
  self.assertEqual(r['profiles'][0]['instagram'],'https://www.instagram.com/example/')
  self.assertEqual(r['profiles'][0]['bio'],'Biography fixture.')
  self.assertEqual(r['group'],G)
  self.assertEqual(len([v for v in c.calls if 'metadata/release_group/' in str(v)]),1)
  self.assertNotIn('musicbrainz.org',c.stats)
 def test_wrong_identity_rejected(self):
  for wrong in ('artist','title','year'):
   with self.subTest(wrong=wrong):
    self.assertFalse(core.enrich(CachedBrainz(wrong=wrong),{**ALBUM,'mbid':G},{},{})['profiles'])
 def test_recovered_artist_reaches_complementary_sources(self):
  album={k:v for k,v in BAND.items() if k!='artist_profiles'}
  with tempfile.TemporaryDirectory() as d:
   site=Path(d)/'site';cache=Path(d)/'cache';core.save(site/'data/catalog.json',[album]);core.save(site/'data/agenda.json',{})
   p=pipe.Pipeline(site,cache,Legacy(),CachedBrainz(album,GID,AID),Extras())
   env={'EXTRA_ENRICHMENT_PERMITTED_SOURCES':'discogs,fanart,theaudiodb','DISCOGS_TOKEN':'x','FANART_API_KEY':'x','THEAUDIODB_API_KEY':'x'}
   with patch.dict('os.environ',env,clear=True):r=p.run_batch([album['id']])
   self.assertEqual(r['extra']['without_artist_id'],0)
   self.assertEqual({name for name,url in p.extra_client.calls},{'discogs','fanart','theaudiodb'})
   self.assertIn(AID,core.load(cache/'extra-enrichment.json',{})['artists'])
   self.assertEqual(core.load(site/'data/catalog.json',[]),[album])
if __name__=='__main__':unittest.main()
