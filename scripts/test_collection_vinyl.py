import datetime as dt,io,json,tempfile,unittest
from pathlib import Path
from PIL import Image
from collection_art import prepare
from vinyl_index import variant,build

DAY=dt.date(2026,12,10)
GID='2887c475-3320-4666-8374-54d8b6376909'
RID='7a2075a2-ab80-4225-b20d-63b6b9c6a20d'
class Fixture:
    def __init__(self):
        self.tmp=tempfile.TemporaryDirectory();self.site=Path(self.tmp.name);(self.site/'data').mkdir()
    def setup(self,catalog,agenda):
        for name,v in [('catalog',catalog),('agenda',agenda)]: (self.site/f'data/{name}.json').write_text(json.dumps(v))
    def close(self):self.tmp.cleanup()
class Tests(unittest.TestCase):
    def test_collection_size_and_reuse(self):
        f=Fixture();self.addCleanup(f.close);f.setup([{'id':'one','cover':'bad','cover_alt':'good'},{'id':'two','cover':'new'}],{'2026-12-09':{'id':'one'},'2026-12-11':{'id':'two'}})
        b=io.BytesIO();Image.new('RGB',(800,800),'orange').save(b,'PNG');calls=[]
        def fetch(url):calls.append(url);return (b.getvalue(),'png') if url=='good' else None
        r=prepare(f.site,DAY,1,fetch);self.assertEqual(list(r),['one']);self.assertEqual(calls,['bad','good']);
        with Image.open(f.site/'collection-art'/r['one']['file']) as image:self.assertEqual(image.size,(400,400))
        calls.clear();self.assertEqual(r,prepare(f.site,DAY,0,fetch));self.assertEqual(calls,[])
    def test_budget_and_fallback(self):
        f=Fixture();self.addCleanup(f.close);f.setup([{'id':'one','cover':'bad'},{'id':'two','cover':'other'}],{'2026-12-10':{'id':'one'},'2026-12-09':{'id':'two'}});calls=[]
        self.assertEqual(prepare(f.site,DAY,1,lambda u:calls.append(u)),{});self.assertEqual(calls,['bad'])
    def release(self,text,fmt='12" Vinyl',status='Official'):
        return {'id':RID,'status':status,'media':[{'format':fmt}],'disambiguation':text}
    def test_documented_colors(self):
        for text,color,finish in [('transparent orange vinyl','orange','clear'),('blue marbled vinyl','blue','marble'),('clear vinyl','clear','clear'),('purple LP','purple','solid')]:
            v=variant(self.release(text));self.assertEqual((v['color'],v['finish']),(color,finish))
        self.assertEqual(variant(self.release('red vinyl with white splatter'))['accent'],'white')
    def test_ambiguous_or_nonvinyl_rejected(self):
        for r in [self.release('blue cover vinyl'),self.release('red vinyl','CD'),self.release('red vinyl',status='Bootleg'),self.release('red blue vinyl'),self.release('picture disc vinyl'),self.release('limited edition vinyl'),self.release('black vinyl')]:self.assertIsNone(variant(r))
    def test_seed_and_no_mutation(self):
        f=Fixture();self.addCleanup(f.close);f.setup([{'id':'test','mbid':GID}],{'2026-12-10':{'id':'test'}});before=(f.site/'data/catalog.json').read_bytes();r=build(f.site,DAY,0);self.assertEqual(r['editions']['test']['color'],'orange');self.assertEqual((f.site/'data/catalog.json').read_bytes(),before)
    def test_auto_variant_and_persistence(self):
        f=Fixture();self.addCleanup(f.close);f.setup([{'id':'one','mbid':RID}],{'2026-12-10':{'id':'one'}});fixture=self
        class Client:
            blocked=set()
            def stage_limit(self,*a):pass
            def mb(self,path,params):
                fixture.assertEqual(params['release-group'],RID);return {'releases':[fixture.release('purple vinyl')]}
        r=build(f.site,DAY,1,Client());self.assertEqual(r['editions']['one']['color'],'purple');self.assertEqual(build(f.site,DAY,0)['editions'],r['editions'])
if __name__=='__main__':unittest.main()
