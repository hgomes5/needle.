import unittest
from preview_index import candidates, first_track, resolve, valid_url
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
if __name__=='__main__':unittest.main()
