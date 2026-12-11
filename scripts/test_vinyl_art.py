import datetime as dt, io, json, tempfile, unittest
from pathlib import Path
from PIL import Image,ImageDraw
from vinyl_art import *
GID='2887c475-3320-4666-8374-54d8b6376909';RID='7a2075a2-ab80-4225-b20d-63b6b9c6a20d';NOW=dt.datetime(2026,12,11,0,0,tzinfo=dt.timezone.utc)
F='https://assets.fanart.tv/fanart/music/disc.png';D='https://i.discogs.com/disc.png';C='https://coverartarchive.org/release/'+RID+'/123.png'
def pic(opaque=False):
    im=Image.new('RGBA',(600,600),(255,255,255,255) if opaque else (0,0,0,0));ImageDraw.Draw(im).ellipse((4,4,595,595),fill='red');b=io.BytesIO();im.save(b,'PNG');return b.getvalue()
def fanart(url=F):return {'cdart':[{'id':'1','url':url,'disc':'1','disc_type':'vinyl','likes':'3'}]}
def release():return {'id':12,'title':'Album','artists':[{'name':'Artist'}],'formats':[{'name':'Vinyl'}],'images':[{'type':'secondary','uri':D}]}
class Mock:
    def __init__(self,fan=True,disc=True,caa=True):self.fan=fan;self.disc=disc;self.caa=caa;self.calls=[];self.counts={}
    def json(self,u,p,h=None):
        self.calls.append(p)
        if p=='fanart':return fanart() if self.fan else {}
        if p=='discogs':return {'results':[{'id':12}]} if 'search?' in u else release() if self.disc else {}
        if p=='mb':return {'releases':[{'id':RID,'status':'Official','media':[{'format':'12" Vinyl'}]}]}
        if p=='caa':return {'images':[{'approved':True,'types':['Medium'],'image':C,'comment':'Vinyl side A'}]} if self.caa else {}
    def image(self,r):return pic()
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.site=Path(self.tmp.name)/'site';(self.site/'data').mkdir(parents=True);self.cache=Path(self.tmp.name)/'cache.json';self.a={'id':'a','mbid':GID,'artist':'Artist','title':'Album'};self.original=json.dumps([self.a]);(self.site/'data/catalog.json').write_text(self.original);(self.site/'data/agenda.json').write_text(json.dumps({'2026-12-11':{'id':'a'}}));self.env={'FANART_API_KEY':'private-fan-key','DISCOGS_TOKEN':'private-discogs-token','VINYL_ART_PERMITTED_SOURCES':'fanart,discogs,caa'}
    def run_build(self,m,env=None,approved=None):return build(self.site,self.cache,6,m,self.env if env is None else env,NOW,approved or {})
    def test_alpha(self):self.assertTrue(disk_png(pic()));self.assertFalse(disk_png(pic(True)));self.assertFalse(disk_png(b'bad'))
    def test_vinyl_not_cd(self):
        doc=fanart();doc['cdart'] += [{'disc_type':'CD','url':F,'likes':999},{'disc_type':'vinyl','disc':'2','url':F,'likes':999},{'disc_type':'vinyl','url':'https://evil.test/image.png'}];self.assertEqual(len(fanart_candidates(doc,GID)),1)
    def test_legacy_and_wrapped(self):
        self.assertEqual(len(fanart_candidates({'albums':{GID:fanart()}},GID)),1);self.assertEqual(len(fanart_candidates({'data':{'albums':[{'release_group_id':GID,**fanart()}]}},GID)),1)
    def test_priority(self):
        m=Mock();out=self.run_build(m);self.assertEqual(out['a']['provider'],'fanart');self.assertEqual(m.calls,['fanart']);self.assertEqual((self.site/'data/catalog.json').read_text(),self.original);self.assertNotIn('private-',self.cache.read_text());self.assertNotIn('private-',(self.site/'vinyl-art/index.json').read_text())
    def test_discogs_fallback_and_no_persistence(self):
        out=self.run_build(Mock(fan=False));self.assertEqual(out['a']['provider'],'discogs');self.assertEqual(out['a']['expires_at'],'2026-12-11T06:00:00+00:00');self.assertEqual(json.loads(self.cache.read_text())['art'],{})
    def test_caa_fallback(self):self.assertEqual(self.run_build(Mock(fan=False,disc=False))['a']['provider'],'caa')
    def test_no_permission_no_public_image(self):self.assertEqual(self.run_build(Mock(),{'FANART_API_KEY':'key','DISCOGS_TOKEN':'key'}),{})
    def test_approved_image(self):self.assertEqual(self.run_build(Mock(),{'FANART_API_KEY':'key'}, {F:{'full_disc':True,'permission':'test permission','credit':'test author'}})['a']['credit'],'test author')
    def test_not_mixed_media(self):self.assertFalse(vinyl_media({'status':'Official','media':[{'format':'CD'},{'format':'Vinyl'}]}));self.assertFalse(discogs_match({**release(),'formats':[{'name':'CD'}]},self.a))
    def test_caa_no_cover_or_unapproved(self):self.assertEqual(caa_candidates({'images':[{'approved':False,'types':['Medium'],'image':C},{'approved':True,'types':['Front'],'image':C}]},RID),[])
    def test_wrong_artist(self):self.assertFalse(discogs_match({**release(),'artists':[{'name':'Other'}]},self.a))
    def test_no_permissions_after_cache(self):self.run_build(Mock());self.assertEqual(self.run_build(Mock(),{}),{})
    def test_error_fallback(self):
        class Error(Mock):
            def json(self,u,p,h=None):
                if p=='fanart':raise RuntimeError('HTTP 503')
                return super().json(u,p,h)
        self.assertEqual(self.run_build(Error())['a']['provider'],'discogs')
if __name__=='__main__':unittest.main()
