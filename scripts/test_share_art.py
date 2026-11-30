import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from share_art import allowed, image_type, prepare

class ShareArtTest(unittest.TestCase):
    def test_allowed(self):
        self.assertTrue(allowed('https://ia800123.us.archive.org/example.jpg'))
        self.assertFalse(allowed('https://archive.org.evil.test/a'))
        self.assertFalse(allowed('http://archive.org/a'))
        self.assertFalse(allowed('https://user@archive.org/a'))
    def test_types(self):
        self.assertEqual(image_type(b'\xff\xd8\xffabc'), 'jpg')
        self.assertEqual(image_type(b'\x89PNG\r\n\x1a\nabc'), 'png')
        self.assertEqual(image_type(b'RIFFxxxxWEBP'), 'webp')
        self.assertIsNone(image_type(b'<html>'))
    def test_prepare(self):
        with tempfile.TemporaryDirectory() as d:
            site = Path(d); (site/'data').mkdir()
            (site/'data/catalog.json').write_text(json.dumps([{'id':'one','cover':'bad','cover_alt':'good'}, {'id':'two','cover':'good'}]))
            (site/'data/agenda.json').write_text(json.dumps({'2026-11-29':{'id':'two'},'2026-11-30':{'id':'one'},'2026-12-01':{'id':'two'},'2026-12-04':{'id':'two'}}))
            def fetch(url):
                if url=='bad': raise ValueError('unavailable')
                return b'\xff\xd8\xffabc','jpg'
            out = prepare(site, dt.date(2026,11,30),fetch)
            self.assertEqual(set(out),{'2026-11-30','2026-12-01'})
            self.assertEqual(out['2026-11-30']['id'],'one')
            self.assertTrue((site/'share-art/2026-11-30.jpg').exists())
            self.assertEqual(json.loads((site/'share-art/index.json').read_text()),out)
if __name__ == '__main__': unittest.main()
