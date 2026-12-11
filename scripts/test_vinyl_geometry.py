import io, unittest, random
from PIL import Image,ImageDraw
from vinyl_geometry import inspect_record
from vinyl_art import fanart_candidates,select,caa_candidates
from test_vinyl_art import GID,RID,F,C

def photo(*,alpha=False,cd=False,offset=True,colored=True,plain=False,complex_bg=False):
    w,h=(900,720) if offset else (720,720);x,y,r=(500,345,286) if offset else (360,360,330)
    im=Image.new('RGBA',(w,h),(0,0,0,0) if alpha else '#e4e0da');d=ImageDraw.Draw(im)
    if complex_bg:
        rng=random.Random(3)
        for _ in range(90):
            bx,by=rng.randrange(w),rng.randrange(h);d.rectangle((bx,by,bx+50,by+40),fill=tuple(rng.randrange(90,230) for _ in range(3))+(255,))
    def circle(rad,fill=None,outline=None,width=1):d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=fill,outline=outline,width=width)
    circle(r,fill='#ab3c52' if colored else '#252525')
    if not plain:
        for q in range(int(r*.45),int(r*.88),9):circle(q,outline='#792139' if colored else '#646464',width=2)
        circle(int(r*.32),fill='#e8ba75')
        circle(int(r*(.125 if cd else .024)),fill=(0,0,0,0) if alpha else '#e4e0da')
    b=io.BytesIO();(im if alpha else im.convert('RGB')).save(b,'PNG' if alpha else 'JPEG',quality=94);return b.getvalue()

class GeometryTests(unittest.TestCase):
    def test_offset_rectangular_color(self):
        out=inspect_record(photo());self.assertIsNotNone(out);c=out['crop'];self.assertAlmostEqual(c['x'],(500-286)/900,delta=.035);self.assertAlmostEqual(c['y'],(345-286)/720,delta=.035);self.assertAlmostEqual(c['w']*900,c['h']*720,delta=2)
    def test_complex_background(self):self.assertIsNotNone(inspect_record(photo(complex_bg=True)))
    def test_alpha_unknown_vinyl(self):self.assertIsNotNone(inspect_record(photo(alpha=True,offset=False),ambiguous=True))
    def test_alpha_unknown_cd(self):self.assertIsNone(inspect_record(photo(alpha=True,cd=True,offset=False),ambiguous=True))
    def test_label_only(self):self.assertIsNone(inspect_record(photo(plain=True),ambiguous=True))
    def test_cover(self):
        im=Image.new('RGB',(800,800),'white');ImageDraw.Draw(im).rectangle((30,30,770,770),fill='red');b=io.BytesIO();im.save(b,'JPEG');self.assertIsNone(inspect_record(b.getvalue()))
    def test_bad_image(self):self.assertIsNone(inspect_record(b'bad'))
    def test_fanart_unknown_visual(self):
        class Client:
            def image(self,r):return photo(alpha=True,offset=False)
        stats={};r=select(fanart_candidates({'cdart':[{'url':F}]},GID),Client(),{}, {'fanart'},stats);self.assertIsNotNone(r);self.assertEqual(stats['accepted_visual_medium'],1)
    def test_caa_label_comment(self):
        self.assertEqual(caa_candidates({'images':[{'approved':True,'types':['Medium'],'image':C,'comment':'Vinyl label side A'}]},RID),[])
    def test_caa_unknown_visual(self):
        class Client:
            def image(self,r):return photo(alpha=True,offset=False)
        r=select(caa_candidates({'images':[{'approved':True,'types':['Medium'],'image':C}]},RID),Client(),{}, {'caa'});self.assertIsNotNone(r)
if __name__=='__main__':unittest.main()
