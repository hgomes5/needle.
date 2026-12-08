import datetime as dt, json, copy, unittest, urllib.error
from unittest.mock import patch
import discovery as d
import update as u
from test_discovery import Fake, group, GID, GID2, DAY

class Matching:
 def __init__(self,groups):self.groups=groups;self.queries=[]
 def mb(self,path,params):self.queries.append(params['query']);return {'release-groups':self.groups}

class Reliability(unittest.TestCase):
 def test_pitchfork_title_only(self):
  raw=b'<rss><channel><item><title>Album a</title><link>https://pitchfork.com/reviews/albums/artist-a-album-a/</link></item></channel></rss>'
  stats={};a=d.parse_feed(raw,'Pitchfork',stats)[0];self.assertTrue(a['title_only']);self.assertEqual(stats['entries'],1)
  wrong={**group(GID2),'title':'Album a','artist-credit':[{'name':'Another artist'}]}
  self.assertEqual(d.query_group(Matching([wrong,group()]),a)['id'],GID)
  self.assertIsNone(d.query_group(Matching([wrong]),a))
 def test_stereogum_combined_and_atom(self):
  raw=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Album Of The Week: Artist a Album a</title><link href="https://stereogum.com/album-of-the-week-artist-a-album-a"/><published>2026-11-30T00:00:00Z</published></entry></feed>'
  a=d.parse_feed(raw,'Stereogum')[0];self.assertEqual(a['published'],'2026-11-30');self.assertEqual(d.query_group(Matching([group()]),a)['id'],GID)
  self.assertIsNone(d.query_group(Matching([group(),{**group(),'id':GID2}]),a))
 def test_bandcamp_accept_only_editorial_pick(self):
  raw=b'<rss><channel><item><title>Artist a, Album a</title><link>https://daily.bandcamp.com/album-of-the-day/artist-a-album-a</link></item><item><title>Artist b, Album b</title><link>https://daily.bandcamp.com/features/artist-b</link></item></channel></rss>'
  rows=d.parse_feed(raw,'Bandcamp');self.assertEqual(len(rows),1);self.assertEqual(rows[0]['artist'],'Artist a');self.assertEqual(rows[0]['title'],'Album a')
 def test_jazz_reviews_require_explicit_high_score(self):
  raw=b'<rss><channel><item><title>A: B</title><link>https://www.allaboutjazz.com/a-b</link><rating>4.5</rating></item><item><title>C: D</title><link>https://www.allaboutjazz.com/c-d</link><rating>3.5</rating></item><item><title>E: F</title><link>https://www.allaboutjazz.com/e-f</link></item></channel></rss>'
  stats={};rows=d.parse_feed(raw,'Jazz',stats);self.assertEqual(len(rows),1);self.assertEqual(stats['filtered'],2);self.assertEqual(rows[0]['editorial_rating'],4.5)
 def test_reject_ep_or_compilation(self):
  a={'artist':'Artist a','title':'Album a'};self.assertIsNone(d.query_group(Matching([group(types=['Compilation']),{**group(),'primary-type':'EP'}]),a))
 def test_wikidata_repair_exact_id_only(self):
  class WD:
   def fetch(self,url):return json.dumps({'results':{'bindings':[{'mbid':{'value':GID},'item':{'value':'http://www.wikidata.org/entity/Q123'},'genreLabel':{'value':'jazz'}},{'mbid':{'value':GID2},'item':{'value':'http://www.wikidata.org/entity/Q999'},'genreLabel':{'value':'rock'}}]}}).encode()
  c=[{'id':'a','mbid':GID,'date':'2026-09-10','genre':''},{'id':'b','mbid':GID2,'date':'1980','genre':'Soul'}]
  self.assertEqual(d.wikidata_genres(WD(),c,DAY),1);self.assertEqual(c[0]['genre'],'jazz');self.assertEqual(c[1]['genre'],'Soul');self.assertEqual(c[0]['genre_source_url'],'https://www.wikidata.org/wiki/Q123')
 def test_rate_budget_and_503_breaker(self):
  c=d.SourceClient();c.stage_limit('recent_feeds',1)
  with patch.object(d.time,'sleep'),patch.object(d.urllib.request,'urlopen',side_effect=urllib.error.HTTPError('https://musicbrainz.org',503,'busy',{},None)):
   with self.assertRaises(d.BudgetReached):c.fetch('https://musicbrainz.org/ws/2/genre/all')
   self.assertEqual(c.stage_requests['recent_feeds'],1)
  c.stage_limit('recent_index',10)
  with patch.object(d.time,'sleep'),patch.object(d.urllib.request,'urlopen',side_effect=urllib.error.HTTPError('https://musicbrainz.org',503,'busy',{},None)):
   with self.assertRaises(urllib.error.HTTPError):c.fetch('https://musicbrainz.org/ws/2/genre/all')
   self.assertIn('musicbrainz.org',c.blocked)
   with self.assertRaises(RuntimeError):c.fetch('https://musicbrainz.org/ws/2/genre/all')
 def test_preserve_state_and_prioritize_recent(self):
  class Trace(Fake):
   def __init__(self):super().__init__();self.stages=[];self.stage='';self.limits={};self.stage_requests={}
   def stage_limit(self,n,l):self.stage=n;self.limits[n]=l;self.stage_requests[n]=0;self.stages.append(n)
  c=[{'id':'existing','artist':'Keep','title':'Keep','date':'1980','kind':'classic','genre':'Jazz','cover':'https://example.com/image.jpg'}];old=copy.deepcopy(c[0]);f=Trace();state={'sources':{'unknown-series':{'ids':[GID2],'checked':'2026-01-01'}},'done':['previous'],'pending_feed':{'old-key':{'artist':'Unknown','title':'Unknown','source':'X','source_url':'https://example.com/a','last_attempt':DAY.isoformat()}}};r={'sources':[],'added_online':0}
  with patch.object(d,'SOURCES',{}),patch.object(d,'EXTRA_SERIES',{}):d.collect(c,DAY,f,state,r,lambda _:None,budget=10)
  self.assertEqual(c[0],old);self.assertIn('unknown-series',state['sources']);self.assertIn('previous',state['done']);self.assertIn('old-key',state['pending_feed']);self.assertLess(f.stages.index('recent_albums'),f.stages.index('classic_index'));self.assertEqual(r['added_online_by_kind'],{'recent':1,'classic':1})
 def test_cached_batch_does_not_need_individual_lookup_for_missing_genre(self):
  class NoGenre(Fake):
   def __init__(self):super().__init__();self.detail=[]
   def mb(self,path,params):
    if path=='release-group' and 'rgid:' in params['query']:return {'release-groups':[group(genre=False)]}
    if path.startswith('release-group/'):self.detail.append(path);raise RuntimeError('unavailable')
    return super().mb(path,params)
  c=[];r={'sources':[],'added_online':0};state={};f=NoGenre()
  with patch.object(d,'SOURCES',{}),patch.object(d,'EXTRA_SERIES',{}):d.collect(c,DAY,f,state,r,lambda _:None,budget=10)
  self.assertTrue(any(a['id']==GID for a in c));self.assertIn(GID,state['done'])
if __name__=='__main__':unittest.main()
