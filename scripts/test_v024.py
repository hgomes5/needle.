import unittest
from enrichment import curated, profile_page, social

class ArtistUpdateTest(unittest.TestCase):
 def test_curated_profile_refreshes_preexisting_data(self):
  a={'id':'akusmi-terra','artist':'Akusmi','title':'Terra Incognita','artist_verified':{'name':'Akusmi','bio':'Old'},'comment':'Preserved'}
  curated([a]);v=a['artist_verified'];self.assertEqual(v['instagram'],'https://www.instagram.com/akusmi/');self.assertEqual(v['photo']['author'],'Alex Kozobolis');self.assertIn('squarespace-cdn.com',v['photo']['original_url']);self.assertEqual(a['comment'],'Preserved')
 def test_official_links_and_portrait(self):
  page=b'''<a href="https://www.instagram.com/akusmi/">Instagram</a><a href="https://www.facebook.com/akusmimusic">Facebook</a><a href="https://www.instagram.com/label/">Label</a><img src="/cover.jpg" alt="Terra Incognita"><img src="/artist.jpg" alt="Akusmi">'''
  p={'name':'Akusmi'};profile_page(p,'https://akusmi.example/',lambda _:page);self.assertEqual(p['instagram'],'https://www.instagram.com/akusmi/');self.assertEqual(p['facebook'],'https://www.facebook.com/akusmimusic');self.assertEqual(p['photo']['url'],'https://akusmi.example/artist.jpg');self.assertIn('Direitos reservados',p['photo']['license'])
 def test_primary_photo_kept_with_external_fallback(self):
  p={'name':'Akusmi','photo':{'url':'https://upload.wikimedia.org/file.jpg'}}
  profile_page(p,'https://akusmi.bandcamp.com/',lambda _:b'<img class="band-photo" src="https://f4.bcbits.com/img/artist.jpg">')
  self.assertEqual(p['photo']['url'],'https://upload.wikimedia.org/file.jpg');self.assertEqual(p['photo_alternatives'][0]['url'],'https://f4.bcbits.com/img/artist.jpg')
 def test_reject_instagram_post_and_unrelated_url(self):
  p={};social(p,'https://instagram.com/p/abc/');social(p,'https://evil.example/akusmi');self.assertEqual(p,{})

if __name__=='__main__':unittest.main()
