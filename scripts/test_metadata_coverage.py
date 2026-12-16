import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import extra_enrichment as extra, metadata_pipeline as pipe, core_metadata as core
from test_extra_enrichment import A,GID,AID,D,Fake
from test_metadata_pipeline import MBUnavailable,Legacy,Extras
TRACKS=[{'type_':'heading','title':'Side A'},{'type_':'track','position':'A1','title':'One','duration':'3:10'},{'type_':'track','position':'B1','title':'Two','duration':'4:20'}]
class CoverageFake(Fake):
 def get(self,p,u,h=None):
  if p=='theaudiodb' and 'album-mb.php' in u:
   self.calls.append((p,u));self.stats[p]=self.stats.get(p,0)+1
   return {'album':[{'idAlbum':'99','strMusicBrainzID':GID,'strArtist':'Band','strAlbum':'Record','intYearReleased':'2024','strLabel':'Album Label'}]}
  if p=='discogs' and '/releases/' in u:
   self.calls.append((p,u));self.stats[p]=self.stats.get(p,0)+1
   return {**D,'tracklist':TRACKS}
  return super().get(p,u,h)
class CoverageTests(unittest.TestCase):
 def test_tracks_count_and_duration(self):
  self.assertEqual(extra.discogs_track_facts({'tracklist':TRACKS}),{'track_count':'2','duration':'7:30'})
 def test_incomplete_duration_or_nested_tracks(self):
  self.assertEqual(extra.discogs_track_facts({'tracklist':[TRACKS[1],{**TRACKS[2],'duration':''}]}),{'track_count':'2'})
  self.assertEqual(extra.discogs_track_facts({'tracklist':[TRACKS[1],{**TRACKS[2],'position':'A1'}]}),{})
  self.assertEqual(extra.discogs_track_facts({'tracklist':[TRACKS[1],{**TRACKS[2],'sub_tracks':[{}]}]}),{})
 def test_different_edition_track_facts_do_not_mix(self):
  out=extra.discogs(CoverageFake(),{**A,'track_count':'3'},'x');self.assertNotIn('duration',out['fields'])
 def test_album_lookup_identity(self):
  album={k:v for k,v in A.items() if k!='label'}
  self.assertEqual(extra.audiodb_album(CoverageFake(),album,'x')['fields']['label'],'Album Label')
  self.assertIsNone(extra.audiodb_album(CoverageFake(),{**album,'date':'2023-01-01'},'x'))
  self.assertIsNone(extra.audiodb_album(CoverageFake(),{**album,'title':'Wrong'},'x'))
 def test_transient_discogs_excluded_from_saved_readiness(self):
  with tempfile.TemporaryDirectory() as d:
   site=Path(d)/'site';cache=Path(d)/'cache';a={k:v for k,v in A.items() if k!='label'};extra.save(site/'data/catalog.json',[a]);extra.save(site/'data/agenda.json',{})
   env={'EXTRA_ENRICHMENT_PERMITTED_SOURCES':'discogs,theaudiodb','DISCOGS_TOKEN':'x','THEAUDIODB_API_KEY':'x'}
   p=pipe.Pipeline(site,cache,Legacy(),MBUnavailable(),CoverageFake())
   with patch.dict(os.environ,env,clear=True):r=pipe.review(p,1,24)
   self.assertEqual(r['effective_ready_saved'],0);self.assertEqual(r['effective_ready_with_temporary_discogs'],1)
   self.assertEqual(r['effective_fields_saved']['label'],1);self.assertEqual(r['effective_fields_saved']['bio'],1)
   self.assertEqual(r['missing_essential_saved']['duration'],1)
   self.assertEqual(r['provider_hits_this_run']['album|theaudiodb'],1)
   self.assertNotIn('discogs',extra.load(cache/'extra-enrichment.json',{})['albums'][GID]);self.assertEqual(extra.load(cache/'extra-enrichment.json',{})['albums'][GID]['theaudiodb']['fields']['label'],'Album Label')
 def test_expired_data_not_counted(self):
  a={**A,'duration':'7:30','track_count':'2'};idx={'artists':{AID:{'theaudiodb':{'provider':'theaudiodb','source':'https://www.theaudiodb.com/artist/1','expires_at':10,'bio':'Bio'}}}}
  self.assertEqual(pipe.effective_coverage([a],{},idx,11)[1],set());self.assertEqual(pipe.effective_coverage([a],{},idx,9)[1],{GID})
if __name__=='__main__':unittest.main()
