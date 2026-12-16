import datetime as dt, json, os, tempfile, time, unittest
from collections import Counter
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlparse, parse_qs
from unittest.mock import patch
import core_metadata as core
import metadata_pipeline as pipe
from test_core_metadata import ALBUM,G,A,R,GROUP,ART,Fake,release

class Response:
 def __init__(self,data):self.data=data
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def read(self,n):return json.dumps(self.data).encode()

class Opener:
 def __init__(self,fail=None):self.fail=fail or {};self.calls=[];self.fake=Fake()
 def open(self,request,timeout):
  url=request.full_url;self.calls.append(url);route=core.mb_route(url)
  if route:
   if route in self.fail:
    code,retry=self.fail[route];headers=Message()
    if retry:headers['Retry-After']='60'
    raise HTTPError(url,code,'test',headers,None)
   parts=urlparse(url).path.split('/');params={k:v[0] for k,v in parse_qs(urlparse(url).query).items()};params.pop('fmt',None)
   return Response(self.fake.mb(parts[3],parts[4] if len(parts)>4 else None,**params))
  return Response(self.fake.get(url,json.loads(request.data) if request.data else None))

class DirectTests(unittest.TestCase):
 def test_search_503_preserves_direct_and_facts(self):
  c=core.Client();o=Opener({'search':(503,False)})
  with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep'):
   with self.assertRaises(RuntimeError):c.mb('release-group',query='example')
   self.assertIn('musicbrainz.org:search',c.blocked);self.assertNotIn('musicbrainz.org',c.blocked)
   v=core.enrich(c,{**ALBUM,'mbid':G},{},{})
   self.assertEqual(v['fields']['duration'],'4:18');self.assertEqual(v['fields']['label'],'Sub Pop Records');self.assertEqual(v['fields']['track_count'],'2')
   self.assertEqual(c.mb_requests['search'],1);self.assertGreater(c.mb_success['lookup'],0)
   self.assertEqual(c.mb_failures['search:503'],1)
 def test_browse_503_uses_release_ids_from_group(self):
  c=core.Client();o=Opener({'browse':(503,False)})
  with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep'):
   v=core.enrich(c,{**ALBUM,'mbid':G},{},{})
   self.assertEqual(v['fields']['duration'],'4:18');self.assertIn('musicbrainz.org:browse',c.blocked);self.assertGreater(c.mb_success['lookup'],1)
 def test_rate_limit_and_lookup_503_stop_host(self):
  for route,code,retry in [('search',429,False),('search',503,True),('lookup',503,False)]:
   with self.subTest(route=route,code=code,retry=retry):
    c=core.Client();o=Opener({route:(code,retry)})
    with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep'):
     with self.assertRaises(RuntimeError):c.mb('release-group',G) if route=='lookup' else c.mb('release-group',query='x')
     with self.assertRaises(RuntimeError):c.mb('artist',A)
     self.assertIn('musicbrainz.org',c.blocked);self.assertEqual(len(o.calls),1)
 def test_daily_collection_search_failure_does_not_suspend_lookup(self):
  from test_metadata_pipeline import Legacy, Extras
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);site=root/'site';cache=root/'cache';a={**ALBUM,'mbid':G}
   core.save(site/'data/catalog.json',[a]);core.save(site/'data/agenda.json',{})
   core.save(site/'data/discovery-health.json',{'mb_collection_block':{'operation':'search','status':503,'retry_after':False,'at':int(time.time())}})
   c=core.Client();p=pipe.Pipeline(site,cache,Legacy(),c,Extras());o=Opener()
   with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep'),patch.dict(os.environ,{},clear=True):r=p.run_batch()
   self.assertEqual(core.load(cache/'core-metadata.json',{})[a['id']]['fields']['duration'],'4:18')
   self.assertIn('musicbrainz.org:search',r['core_blocked']);self.assertGreater(r['mb_route_success']['lookup'],0)
   self.assertNotIn('musicbrainz.org',r['core_blocked'])
 def test_legacy_and_core_share_route_circuit_and_memo(self):
  from test_metadata_pipeline import Extras
  class OriginalClient:
   def __init__(self):self.blocked=set();self.requests=Counter();self.stage_requests=Counter();self.failures=Counter()
   def mb(self,*args):raise AssertionError('unshared legacy network path')
  class Original:
   SourceClient=OriginalClient
   def enrich_queue(self,catalog,agenda,day,client,budget,target_ids):
    with self.test.assertRaises(RuntimeError):client.mb('release-group',{'query':'fail'})
    self.test.assertEqual(client.mb('release-group/'+G,{'inc':'artist-credits+releases+genres+url-rels'})['id'],G)
    return {'attempted':1,'completed_ids':[catalog[0]['id']],'blocked_hosts':list(client.blocked)}
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);site=root/'site';cache=root/'cache';a={**ALBUM,'mbid':G}
   core.save(site/'data/catalog.json',[a]);core.save(site/'data/agenda.json',{})
   c=core.Client();old=Original();old.test=self;p=pipe.Pipeline(site,cache,old,c,Extras());o=Opener({'search':(503,False)})
   with patch.object(core,'build_opener',return_value=o),patch.object(core.time,'sleep'),patch.dict(os.environ,{},clear=True):r=p.run_batch([a['id']])
   self.assertFalse(r['errors']);self.assertEqual(r['legacy_requests']['musicbrainz.org'],1)
   self.assertEqual(sum('/release-group/'+G in u and core.host(u)=='musicbrainz.org' for u in o.calls),1)
   self.assertIn('musicbrainz.org:search',r['core_blocked']);self.assertNotIn('musicbrainz.org',r['core_blocked'])
 def test_cached_group_is_used_without_search(self):
  c=Fake();v=core.enrich(c,ALBUM,{}, {'group':G})
  self.assertEqual(v['fields']['duration'],'4:18');self.assertFalse(any(len(x)==3 and x[2].get('query') for x in c.calls))
 def test_retry_earlier_incomplete_without_reset_and_no_starvation(self):
  a={**ALBUM,'id':'old','mbid':G};b={**ALBUM,'id':'new','mbid':G};state={'old':{'identity':pipe.identity(a),'checked':100,'retry':True}}
  self.assertEqual(set(pipe.choose([a,b],{},state,dt.date(2026,12,16),set(),2,101,{})),{'old','new'})
  state['old']['direct_revision']=1
  self.assertEqual(pipe.choose([a,b],{},state,dt.date(2026,12,16),set(),2,101,{}),['new'])
 def test_verified_track_mapping_uses_direct_edition_and_year(self):
  class Track(Fake):
   def __init__(self,wrong=False):super().__init__();self.wrong=wrong;self.blocked={'musicbrainz.org:search'}
   def get(self,url,payload=None):
    if '/metadata/lookup/' in url:return {'artist_credit_name':ALBUM['artist'],'release_name':ALBUM['title'],'recording_name':'Track 1','release_mbid':R}
    return super().get(url,payload)
   def mb(self,k,id=None,**params):
    data=super().mb(k,id,**params)
    if k=='release-group' and id==G and self.wrong:return {**data,'first-release-date':'1900'}
    return data
  a={**ALBUM,'tracks':[{'title':'Track 1'}]}
  with patch.dict(os.environ,{'LISTENBRAINZ_TOKEN':'test'}):
   self.assertEqual(core.group(Track(),a,{},[]).get('id'),G)
   self.assertEqual(core.group(Track(True),a,{},[]),{})
 def test_no_mapping_with_no_track_or_token(self):
  c=Fake()
  with patch.dict(os.environ,{},clear=True):self.assertEqual(core.recover_group_from_track(c,{**ALBUM,'tracks':[{'title':'Track 1'}]},[]),{})
  self.assertEqual(c.calls,[])

if __name__=='__main__':unittest.main()
