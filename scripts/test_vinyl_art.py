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
    def test_explicit_vinyl_variants_and_missing_type(self):
        rows=[{'url':F,'disc':'1','format':'12-inch Vinyl'}, {'url':F,'disc':'1'}, {'url':F,'disc':'1','disc_type':'CD'}]
        stats={};self.assertEqual(len(fanart_candidates({'albums':[{'release_group_id':GID,'cdart':rows}]},GID,stats)),2)
        self.assertEqual(stats,{'raw_cdart':3,'unclassified_disc':1,'cd_or_other_disc':1})
    def test_missing_type_visual_review(self):
        doc={'cdart':[{'url':F,'disc':'1'}]};self.assertTrue(fanart_candidates(doc,GID)[0]['unclassified'])
        self.assertIsNone(select(fanart_candidates(doc,GID),Mock(),{}, {'fanart'}))
        self.assertEqual(len(fanart_candidates(doc,GID,{}, {F:{'full_disc':True,'permission':'test'}})),1)
    def test_jpeg_centered_record(self):
        im=Image.new('RGB',(600,600),'white');ImageDraw.Draw(im).ellipse((5,5,594,594),fill='#202020');ImageDraw.Draw(im).ellipse((220,220,380,380),fill='red');b=io.BytesIO();im.save(b,'JPEG');raw=b.getvalue()
        self.assertTrue(opaque_record(raw));self.assertFalse(disk_png(raw))
        class Photo(Mock):
            def image(self,r):return raw
        result=self.run_build(Photo(fan=False))['a'];self.assertEqual(result['provider'],'discogs');self.assertIsNotNone(result.get('crop'));self.assertLess(result['crop']['w'],.99)
    def test_reject_opaque_cover_or_small_record(self):
        for shape in ('rectangle','small','offset'):
            im=Image.new('RGB',(600,600),'white');d=ImageDraw.Draw(im)
            if shape=='rectangle':d.rectangle((5,5,595,595),fill='black')
            elif shape=='small':d.ellipse((140,140,460,460),fill='black')
            else:d.ellipse((5,80,540,615),fill='black')
            b=io.BytesIO();im.save(b,'JPEG');self.assertFalse(opaque_record(b.getvalue()),shape)
    def test_examine_more_than_four(self):
        candidates=[{'provider':'discogs','url':f'https://i.discogs.com/{n}.jpg'} for n in range(8)]
        class Images:
            def image(self,r):return pic() if r['url'].endswith('/6.jpg') else b'bad'
        stats={};self.assertEqual(select(candidates,Images(),{}, {'discogs'},stats)['url'],candidates[6]['url']);self.assertEqual(stats['image_attempts'],7)
    def test_retry_503(self):
        from unittest.mock import patch,MagicMock
        response=MagicMock();response.__enter__.return_value.read.return_value=b'{}'
        error=HTTPError('https://coverartarchive.org/',503,'unavailable',{},None)
        with patch('vinyl_art.urlopen',side_effect=[error,response]), patch('vinyl_art.time.sleep'):
            client=Client();self.assertEqual(client.json('https://coverartarchive.org/','caa'),{});self.assertEqual(client.counts['caa'],2);self.assertNotIn('caa',client.blocked)
    def test_image_api_independent(self):
        from unittest.mock import patch,MagicMock
        response=MagicMock();response.__enter__.return_value.read.return_value=b'{}'
        error=HTTPError(D,403,'denied',{},None)
        with patch('vinyl_art.urlopen',side_effect=[error,response]), patch('vinyl_art.time.sleep'):
            client=Client()
            with self.assertRaises(RuntimeError):client.image({'url':D,'provider':'discogs'})
            self.assertEqual(client.json('https://api.discogs.com/releases/12','discogs'),{});self.assertNotIn('discogs',client.blocked)
if __name__=='__main__':unittest.main()
