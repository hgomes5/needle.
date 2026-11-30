import unittest
from enrichment import credit_fields,curated,links,enrich
class EnrichmentTests(unittest.TestCase):
 def test_track_credits(self):
  detail={'relations':[{'type':'producer','artist':{'name':'A'}}],'media':[{'tracks':[{'recording':{'relations':[{'type':'producer','artist':{'name':'A'}},{'type':'recorded at','place':{'name':'Studio'}},{'type':'mix','artist':{'name':'B'}}]}}]}]}
  self.assertEqual(credit_fields(detail),{'producers':'A','studio':'Studio','mixing':'B'})
 def test_seed_does_not_replace_existing(self):
  a={'id':'miles-kind','title':'Kind of Blue','artist':'Miles Davis','bits':16};curated([a]);self.assertEqual(a['bits'],16)
  b={'id':'akusmi-terra','title':'Terra Incognita','artist':'Akusmi'};curated([b]);self.assertEqual(b['mastering'],'Zino Mikorey')
 def test_sources_not_inferred_audio(self):
  a={};links(a,[{'url':{'resource':'https://www.qobuz.com/gb-en/album/example/123'}},{'url':{'resource':'https://tidal.com/album/123'}}]);self.assertEqual(a['tidal'],'https://tidal.com/album/123');self.assertIn('audio_links',a);self.assertNotIn('bits',a)
 def test_spotify_album_only(self):
  aid='1weenld61qoidwYuZ1GESA';a={}
  for url in ['https://open.spotify.com/artist/'+aid,'https://evil.example/album/'+aid,'http://open.spotify.com/album/'+aid,'https://open.spotify.com/album/not-an-id']:
   links(a,[{'url':{'resource':url}}]);self.assertNotIn('spotify',a)
  links(a,[{'url':{'resource':'https://open.spotify.com/intl-pt/album/'+aid+'?si=test'}}]);self.assertEqual(a['spotify'],'https://open.spotify.com/album/'+aid)
 def test_original_and_cd_separate(self):
  a={'date':'1959-01-01','title':'Example','artist':'Example'}
  g={'id':'g','artist-credit':[]}
  def mb(path,params):
   if path=='release':return {'releases':[{'id':'r','status':'Official','date':'1959','media':[{'format':'12" Vinyl'}]},{'id':'c','status':'Official','date':'2000','media':[{'format':'CD'}]}]}
   return {'relations':[{'type':'producer','artist':{'name':'Producer'}}],'media':[]}
  enrich(a,g,mb,None,{});self.assertEqual(a['cd_source'],'https://musicbrainz.org/release/c');self.assertNotIn('bits',a);self.assertEqual(a['producers'],'Producer')
if __name__=='__main__':unittest.main()
