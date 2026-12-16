import unittest, tempfile, time
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import field_metadata as field
import core_metadata as core
import extra_enrichment as extra
import discovery
import metadata_pipeline as pipe
from test_core_metadata import ALBUM,G,release
from test_metadata_pipeline import MBUnavailable,Legacy,Extras
from test_metadata_resilience import Flaky

A={'id':'independent-1','artist':'Example artist','title':'Example record','date':'2024-06-03'}
def edition(cid=123,year=2024,count=2):
 return dict(wrapperType='collection',collectionType='Album',collectionId=cid,collectionName=A['title'],artistName=A['artist'],releaseDate=f'{year}-06-03T00:00:00Z',trackCount=count,collectionViewUrl=f'https://music.apple.com/pt/album/example/{cid}')
def tracks(r,ms=(60000,90000)):
 return [r]+[dict(kind='song',collectionId=r['collectionId'],collectionName=r['collectionName'],discNumber=1,trackNumber=i+1,trackTimeMillis=v) for i,v in enumerate(ms)]
class Apple:
 def __init__(self,editions=None,lookup=None):
  self.editions=[edition()] if editions is None else editions;self.rows=lookup or {};self.calls=[];self.stats=Counter();self.errors=Counter();self.outcomes=Counter()
 def get(self,path,**kw):
  self.calls.append((path,kw));self.stats[path]+=1
  if path=='search':return self.editions
  r=next(r for r in self.editions if r['collectionId']==kw['id']);return self.rows.get(kw['id'],tracks(r))
class Fields(unittest.TestCase):
 def test_valid(self):
  r=field.lookup(A,Apple());self.assertEqual((r['track_count'],r['duration']),('2','2:30'))
 def test_missing_track(self):self.assertIsNone(field.lookup(A,Apple(lookup={123:tracks(edition(),(60000,))})))
 def test_zero_duration(self):self.assertIsNone(field.lookup(A,Apple(lookup={123:tracks(edition(),(60000,0))})))
 def test_duplicate_position(self):
  rows=tracks(edition());rows[-1]['trackNumber']=1;self.assertIsNone(field.lookup(A,Apple(lookup={123:rows})))
 def test_wrong_year(self):self.assertIsNone(field.lookup(A,Apple([edition(year=2025)])))
 def test_ambiguous_editions(self):self.assertIsNone(field.lookup(A,Apple([edition(),edition(456)],{456:tracks(edition(456),(60000,120000))})))
 def test_equal_facts(self):self.assertEqual(field.lookup(A,Apple([edition(),edition(456)]))['duration'],'2:30')
 def test_no_overwrite(self):
  e={'fields':{'track_count':'3'}};self.assertNotEqual(field.fill(A,e,Apple(),0),'matched');self.assertEqual(e['fields'],{'track_count':'3'})
 def test_field_provenance(self):
  e={};self.assertEqual(field.fill(A,e,Apple(),123),'matched');self.assertEqual(e['field_provenance']['duration']['edition_id'],123);self.assertEqual(e['fields']['duration'],'2:30')
 def test_independent_pipeline(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);site=root/'site';cache=root/'cache';core.save(site/'data/catalog.json',[A]);core.save(site/'data/agenda.json',{});agenda=(site/'data/agenda.json').read_bytes()
   p=pipe.Pipeline(site,cache,Legacy(),MBUnavailable(),Extras(),Apple())
   with patch.dict('os.environ',{'EXTRA_ENRICHMENT_PERMITTED_SOURCES':''},clear=True):r=p.run_batch([A['id']])
   self.assertFalse(r['errors']);self.assertEqual(r['apple']['outcomes']['matched'],1);e=core.load(cache/'core-metadata.json',{})[A['id']];self.assertEqual(e['fields']['duration'],'2:30');self.assertEqual(e['fields']['track_count'],'2');self.assertEqual((site/'data/agenda.json').read_bytes(),agenda);self.assertEqual(core.load(site/'data/catalog.json',[]),[A])
 def test_recording_length(self):
  r=release(lengths=(None,1000));r['media'][0]['tracks'][0]['recording']={'length':2000};self.assertEqual(core.release_fields(r)[0]['duration'],'0:03')
 def test_tadb_name_without_id(self):
  class C:
   def get(self,provider,url):
    assert 'searchalbum.php' in url;return {'album':[{'idAlbum':'5','strArtist':A['artist'],'strAlbum':A['title'],'intYearReleased':'2024','strLabel':'Example label','strGenre':'Jazz'}]}
  r=extra.audiodb_album(C(),A,'test');self.assertEqual(r['fields'],{'label':'Example label','genre':'Jazz'})
 def test_rss_quoted(self):
  raw=b'<rss><channel><item><title>Album of the Week: Artist: &quot;Record, Vol. 1&quot;</title><link>https://www.stereogum.com/123/review/</link></item></channel></rss>';stats={};r=discovery.parse_feed(raw,'Stereogum',stats);self.assertEqual((r[0]['artist'],r[0]['title']),('Artist','Record, Vol. 1'))
 def test_rss_missing_rating(self):
  raw=b'<rss><channel><item><title>Artist: Record</title><link>https://www.allaboutjazz.com/record</link></item></channel></rss>';stats={};self.assertEqual(discovery.parse_feed(raw,'Jazz',stats),[]);self.assertEqual(stats['rating_missing'],1)
 def test_rss_identity(self):
  a={'title':A['title'],'headline':A['artist']+' '+A['title'],'source_url':'https://pitchfork.com/reviews/albums/example-artist-example-record/'};self.assertEqual(discovery.resolve_editorial_identity(a,Apple())['artist'],A['artist'])
 def test_retry_after_recovery(self):
  c=core.Client();o=Flaky({'lookup':(503,True)})
  with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep') as sleep:
   self.assertTrue(c.mb('release-group',G));self.assertEqual(c.mb_recovered['lookup'],1);sleep.assert_any_call(60)
if __name__=='__main__':unittest.main()
