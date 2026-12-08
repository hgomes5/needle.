import datetime as dt,json,unittest,copy, tempfile
from pathlib import Path
from unittest.mock import patch
import discovery as d
import update as u
DAY=dt.date(2026,12,8)
GID='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';GID2='bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';AID='cccccccc-cccc-4ccc-8ccc-cccccccccccc'
def group(gid=GID,date='2026-09-10',types=None,genre=True):
 return {'id':gid,'title':'Album '+gid[0],'artist-credit':[{'name':'Artist '+gid[0],'artist':{'id':AID}}],'first-release-date':date,'primary-type':'Album','secondary-types':types or [],'genres':[{'name':'Jazz','count':3}] if genre else []}
class Fake:
 def __init__(self,fail=False):self.blocked=set();self.fail=fail;self.requests={}
 def fetch(self,url):
  if 'pitchfork.com' in url:return b'<rss><channel><item><title>A: B Album Review | Pitchfork</title><link>https://pitchfork.com/reviews/a-b/</link></item></channel></rss>'
  if 'stereogum' in url:return b'<rss><channel><item><title>Album Of The Week: A: B</title><link>https://stereogum.com/a-b/</link></item></channel></rss>'
  if 'genre/all' in url:return ('Jazz\n'+'\n'.join('genre '+str(i) for i in range(120))).encode()
  raise RuntimeError(url)
 def mb(self,path,params):
  if self.fail:self.blocked.add('musicbrainz.org');raise RuntimeError('503')
  if path.startswith('series/'):return {'relations':[{'release-group':{'id':GID}},{'release-group':{'id':GID2}}]}
  if path=='release-group' and 'rgid:' in params['query']:return {'release-groups':[group(),group(GID2,'1980')]}
  if path=='release-group':return {'release-groups':[]}
  if path.startswith('release-group/'):return group(path.split('/')[-1])
  raise RuntimeError(path)
class DiscoveryTest(unittest.TestCase):
 def test_seed_idempotent(self):
  c=[];self.assertEqual(d.bootstrap(c,DAY),21);self.assertEqual(d.bootstrap(c,DAY),0);self.assertEqual(len({x['id'] for x in c}),21);self.assertTrue(all(x['genre'] for x in c))
 def test_dates(self):
  self.assertEqual(d.kind_for({'date':'2026-06-08'},DAY),'recent');self.assertEqual(d.kind_for({'date':'2026-06-07'},DAY),'classic');self.assertEqual(d.kind_for({'date':'2026-06'},DAY),None);self.assertEqual(d.kind_for({'date':'2026-05'},DAY),'classic');self.assertEqual(d.kind_for({'date':'2026-12-09'},DAY),None)
 def test_type(self):
  self.assertIsNone(d.from_group(group(types=['Compilation']),'a','b',DAY));self.assertEqual(d.from_group(group(types=['Live']),'a','b',DAY)['type'],'Ao vivo')
 def test_feed_formats(self):
  f=Fake();self.assertEqual(d.parse_feed(f.fetch(d.FEEDS['Pitchfork · Best New Albums']),'x')[0]['title'],'B');self.assertEqual(d.parse_feed(f.fetch(d.FEEDS['Stereogum · Album of the Week']),'x')[0]['artist'],'A')
 def test_json_xml_html(self):
  self.assertEqual(list(d.series_ids({'relations':[{'release-group':{'id':GID}}]})),[GID]);self.assertEqual(list(d.series_xml(f'<metadata xmlns="http://musicbrainz.org/ns/mmd-2.0#"><series><relation-list><relation><release-group id="{GID}"/></relation></relation-list></series></metadata>'.encode())),[GID]);p=d.SeriesRows();p.feed(f'<table><tr><td>12</td><td>1980</td><td><a href="/release-group/{GID}">Album</a></td><td>Artist</td></tr></table>');self.assertEqual(p.rows[GID]['number'],'12')
 def test_collect_success(self):
  c=[];state={};r={'sources':[],'added_online':0};snap=[]
  with patch.object(d,'SOURCES',{}),patch.object(d,'EXTRA_SERIES',{}):d.collect(c,DAY,Fake(),state,r,lambda s:snap.append(copy.deepcopy(s)),budget=10)
  self.assertEqual(r['added_online'],2);self.assertEqual(r['indexed'],2);self.assertEqual(r['pending_index'],0);self.assertEqual({a['kind'] for a in c},{'recent','classic'});self.assertTrue(snap)
 def test_503_preserves_cached_index(self):
  c=[];d.bootstrap(c,DAY);state={'sources':{'9e28cd79-7a4c-4f19-ac8c-7818568c4c1f':{'ids':[GID],'checked':'2026-10-01'}}};r={'sources':[],'added_online':0}
  d.collect(c,DAY,Fake(True),state,r,lambda s:None,budget=10)
  self.assertEqual(len(c),21);self.assertEqual(r['indexed'],1);self.assertEqual(r['pending_index'],1);self.assertEqual(r['added_online'],0);self.assertTrue(any(x['status']=='error' for x in r['sources']))
 def test_preserve_id(self):
  c=[{'id':'original','artist':'A','title':'B','date':'1970','kind':'classic','genre':'Jazz'}];self.assertFalse(d.add(c,{'id':GID,'mbid':GID,'artist':'A','title':'B','date':'1970','kind':'classic','genre':'Rock'}));self.assertEqual(c[0]['id'],'original');self.assertEqual(c[0]['genre'],'Jazz');self.assertEqual(c[0]['mbid'],GID)
 def test_genre_vocabulary(self):self.assertEqual(d.official_genres({'tags':[{'name':'Jazz','count':1},{'name':'favourites','count':5}]},{'jazz'}),[{'name':'Jazz','count':1}])
 def test_schedule_and_migration(self):
  c=[];d.bootstrap(c,DAY);block=dt.date(2026,12,10);a=u.schedule(c,{},block,9);self.assertEqual(len(a),10);self.assertEqual(len(set(v['id'] for v in a.values())),10);self.assertEqual(sum(v['kind']=='recent' for v in a.values()),7);self.assertEqual(a,u.schedule(c,a.copy(),block,9));self.assertGreater(u.migrate(c,dt.date(2027,7,1)),0)
 def test_fallback_explicit(self):
  c=[];d.bootstrap(c,DAY);c=[a for a in c if a['kind']=='classic'];block=dt.date(2026,12,10);a=u.schedule(c,{},block,9);self.assertEqual(len(a),10);self.assertEqual(sum('requested_kind' in v for v in a.values()),7)
if __name__=='__main__':unittest.main()
