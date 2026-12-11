import unittest, io, json, tempfile, urllib.error
from pathlib import Path
from unittest.mock import patch
import itunes_index as mod
from itunes_index import candidates, first_track, resolve, valid_url
class TestPreview(unittest.TestCase):
 def setUp(self):
  self.a={'title':'Kind of Blue','artist':'Miles Davis','date':'1959','track_count':5,'sample_tracks':['So What','Flamenco Sketches']}
  self.c={'wrapperType':'collection','collectionType':'Album','collectionName':'Kind of Blue','artistName':'Miles Davis','collectionId':123,'releaseDate':'2009-01-01','trackCount':6,'collectionViewUrl':'https://music.apple.com/pt/album/kind-of-blue/123'}
  self.t={'wrapperType':'track','kind':'song','collectionName':'Kind of Blue','collectionId':123,'discNumber':1,'trackNumber':1,'trackName':'So What','previewUrl':'https://audio-ssl.itunes.apple.com/test.m4a'}
 def test_reissue(self): self.assertEqual(candidates(self.a,[self.c]),[self.c]);self.assertEqual(first_track(self.a,self.c,[self.t])['title'],'So What')
 def test_original_first(self):
  orig=dict(self.c,releaseDate='1959-08-17',trackCount=5,collectionId=456);self.assertEqual(candidates(self.a,[self.c,orig]),[orig,self.c])
 def test_wrong_artist(self): self.assertEqual(candidates(self.a,[dict(self.c,artistName='Other')]),[])
 def test_wrong_track(self):
  for t in (dict(self.t,trackNumber=2),dict(self.t,discNumber=2),dict(self.t,trackName='Other')):self.assertIsNone(first_track(self.a,self.c,[t]))
 def test_spoof(self): self.assertFalse(valid_url('https://itunes.apple.com.evil.test/preview'))
 def test_resolve(self):
  outer=self
  class C:
   def get(self,path,**params): return [outer.c] if path=='search' else [outer.t]
  self.assertEqual(resolve(self.a,C())['title'],'So What')
 def test_song_fallback(self):
  outer=self
  class C:
   def get(self,path,**params):
    return [] if params['entity']=='album' else [dict(outer.t,artistName='Miles Davis',collectionViewUrl=outer.c['collectionViewUrl'])]
  self.assertEqual(resolve(self.a,C())['title'],'So What')
 def test_song_fallback_rejects_other_artist(self):
  outer=self
  class C:
   def get(self,path,**params):
    return [] if params['entity']=='album' else [dict(outer.t,artistName='Another artist',collectionViewUrl=outer.c['collectionViewUrl'])]
  self.assertIsNone(resolve(self.a,C()))
 def test_song_fallback_rejects_wrong_album(self):
  outer=self
  class C:
   def get(self,path,**params):
    return [] if params['entity']=='album' else [dict(outer.t,artistName='Miles Davis',collectionName='Other Album',collectionViewUrl=outer.c['collectionViewUrl'])]
  self.assertIsNone(resolve(self.a,C()))
 def test_known_pugnello_lookup(self):
  a={'artist':'Gilla Band','title':'Pugnello','sample_tracks':['The Angelus']}
  c=dict(self.c,collectionId=6778540217,collectionName='Pugnello',artistName='Gilla Band')
  t=dict(self.t,collectionId=6778540217,collectionName='Pugnello',artistName='Gilla Band',trackName='The Angelus')
  class C:
   def get(self,path,**params):
    assert path=='lookup' and params['id']==6778540217
    return [c,dict(t,trackNumber=2),t]
  self.assertEqual(resolve(a,C())['title'],'The Angelus')
 def test_missing_catalog_sample_does_not_prevent_preview(self):
  a=dict(self.a);a.pop('sample_tracks')
  result=first_track(a,self.c,[self.t]);self.assertEqual(result['title'],'So What');self.assertTrue(valid_url(result['url']))
 def test_retry_502(self):
  client=mod.Client();err=urllib.error.HTTPError('https://itunes.apple.com/search',502,'Bad Gateway',{},None)
  with patch.object(client,'wait') as wait, patch('urllib.request.urlopen',side_effect=[err,io.BytesIO(b'{"results":[]}')]):
   self.assertEqual(client.get('search',term='test'),[]);self.assertEqual(client.requests,2);self.assertIn(unittest.mock.call(5),wait.call_args_list)
 def test_retry_after(self):
  client=mod.Client();err=urllib.error.HTTPError('https://itunes.apple.com/search',429,'Too many requests',{'Retry-After':'12'},None)
  with patch.object(client,'wait') as wait, patch('urllib.request.urlopen',side_effect=[err,io.BytesIO(b'{"results":[]}')]):
   self.assertEqual(client.get('search',term='test'),[]);self.assertIn(unittest.mock.call(12.0),wait.call_args_list)
 def test_persistent_failure(self):
  client=mod.Client();err=urllib.error.HTTPError('https://itunes.apple.com/search',502,'Bad Gateway',{},None)
  with patch.object(client,'wait'),patch('urllib.request.urlopen',side_effect=err):
   with self.assertRaises(mod.TransientError):client.get('search',term='test')
   self.assertEqual(client.requests,3)
 def test_batch_continues_after_single_failure(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d); albums=[dict(self.a,id='a',genre='Jazz'),dict(self.a,id='b',genre='Jazz')];(base/'catalog.json').write_text(json.dumps(albums));(base/'agenda.json').write_text('{}')
   result={'url':'https://audio-ssl.itunes.apple.com/test.m4a','title':'So What','store':self.c['collectionViewUrl'],'album':self.a['title'],'artist':self.a['artist']}
   with patch.object(mod,'BASE',base),patch.object(mod.Client,'wait'),patch.object(mod,'resolve',side_effect=[mod.TransientError('502'),result]),patch('sys.argv',['preview_index.py','--budget','10']):mod.main()
   data=json.loads((base/'preview-index.json').read_text());self.assertNotIn('a',data);self.assertEqual(data['b']['url'],result['url'])
if __name__=='__main__':unittest.main()
