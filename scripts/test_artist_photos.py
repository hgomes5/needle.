import io,json,tempfile,unittest
from pathlib import Path
from PIL import Image
from artist_photos import prepare,licensed,allowed
class PortraitTest(unittest.TestCase):
 def test_cache(self):
  p={'url':'https://upload.wikimedia.org/a.jpg','source':'https://commons.wikimedia.org/wiki/File:a.jpg','license':'CC BY 4.0','author':'A','license_url':'https://creativecommons.org/licenses/by/4.0/'}
  self.assertTrue(licensed(p));self.assertFalse(licensed(dict(p,license='Direitos reservados')));self.assertFalse(allowed('https://upload.wikimedia.org.example.com/a'))
  with tempfile.TemporaryDirectory() as t:
   s=Path(t);(s/'data').mkdir();(s/'data/catalog.json').write_text(json.dumps([{'id':'a','artist_profiles':[{'photo':p},{'photo':dict(p,url='https://upload.wikimedia.org/b.jpg',license='Direitos reservados')}]}]));(s/'data/agenda.json').write_text('{}');b=io.BytesIO();Image.new('RGB',(1000,800)).save(b,'PNG');calls=[]
   def fetch(u):calls.append(u);return b.getvalue()
   idx=prepare(s,fetch);self.assertEqual(calls,[p['url']]);self.assertEqual(len(idx),1)
   with Image.open(s/idx[p['url']]) as im:self.assertEqual(im.size,(900,720));self.assertEqual(im.format,'WEBP')
if __name__=='__main__':unittest.main()
