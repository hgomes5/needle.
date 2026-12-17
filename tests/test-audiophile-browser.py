"""Chromium acceptance with simulated fetches; never accesses production."""
from pathlib import Path
import re, os, datetime as dt
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright
site=Path(__file__).resolve().parents[1]/'site'
today=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date().isoformat()
old='2026-01-01'
albums=[{'id':'lex','artist':'Lex Walton','title':'ULTIMATE LOVE FOREVER','date':'2026-08-26','kind':'recent','genre':'Noise pop','comment':'Guitarras e vozes.'},{'id':'jazz','artist':'Miles Davis','title':'Kind of Blue','date':'1959-08-17','kind':'classic','genre':'Jazz'}]
long_title=os.environ.get('NEEDLE_TEST_LONG_TITLE')=='1'
if long_title: albums[0].update(title='It Takes a Nation of Millions to Hold Us Back',artist='Public Enemy',genre='conscious hip hop, east coast hip hop, experimental hip hop, hardcore hip hop, hip hop, political hip hop, turntablism',date='1988-06-28',kind='classic')
expected_title=albums[0]['title']
core={'lex':{'fields':{'label':'Sub Pop Records'},'listenbrainz':{'source':'https://listenbrainz.org/album/example','listens':3148,'listeners':294,'tags':['noise pop']}}}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w,h,dpr in [(1920,1080,1),(1366,768,1),(390,844,2),(320,640,3),(1366,768,2)]:
        c=browser.new_context(viewport={'width':w,'height':h},service_workers='block',reduced_motion='reduce',device_scale_factor=dpr)
        p=c.new_page();errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        def route_image(r):
            u=urlparse(r.request.url)
            if u.netloc=='needle.test' and u.path.startswith('/audio-gear/'):
                f=site/'audio-gear'/Path(u.path).name
                if f.is_file():return r.fulfill(path=f,content_type='image/webp')
            r.abort()
        p.route('**/*',route_image)
        html=re.sub(r'<script[^>]*></script>|<link[^>]*>','',(site/'index.html').read_text());p.set_content(html.replace('<head>','<head><base href="https://needle.test/">'),wait_until='domcontentloaded');p.add_style_tag(content=(site/'style.css').read_text());p.add_style_tag(content=(site/'audiophile.css').read_text())
        p.evaluate('''({albums,today,old,core})=>{const store=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)}});window.fetch=async u=>{u=String(u);return u.endsWith('/catalog.json')?new Response(JSON.stringify(albums)):u.endsWith('/agenda.json')?new Response(JSON.stringify({[today]:{id:'lex'},[old]:{id:'jazz'}})):u.endsWith('/core-metadata/index.json')?new Response(JSON.stringify(core)):new Response('',{status:404})};location.hash='audiofilia'}''',{'albums':albums,'today':today,'old':old,'core':core})
        for name in ('wrapped-share.js','cover-motion.js','reveal-preview.js','native-links.js','source-links.js','vinyl-art.js','sync-config.js','sync-core.js','sync-qr.js','sync-client.js','audiophile.js','audiophile-ui.js','app.js'):p.add_script_tag(content=(site/name).read_text())
        p.locator('.audio-page').wait_for(timeout=5000);assert 'Revela o álbum de hoje' in p.locator('#main').inner_text();assert expected_title not in p.locator('#main').inner_text()
        assert 'Curvas ilustrativas' not in p.locator('#main').inner_text()
        def check_square(img):
            info=img.evaluate('''i=>{const p=i.parentElement,b=i.getBoundingClientRect(),r=p.getBoundingClientRect();return {w:b.width,h:b.height,pw:r.width,ph:r.height,fit:getComputedStyle(i).objectFit}}''')
            assert info['fit']=='cover' and abs(info['w']-info['h'])<=1 and abs(info['pw']-info['ph'])<=1 and abs(info['w']-info['pw'])<=3 and abs(info['h']-info['ph'])<=3, info
        def check_photo(img,model):
            info=img.evaluate("""i=>({url:i.currentSrc,render:getComputedStyle(i).imageRendering,width:i.getBoundingClientRect().width,srcset:i.srcset})""")
            expected=512 if info['width']*dpr>256 else 256
            assert info['url'].endswith(f'/{model}-{expected}.webp?v=0.6.1'),info
            assert info['render']=='auto' and '256w' in info['srcset'] and '512w' in info['srcset'],info
        def check_title():
            p.wait_for_timeout(150)
            info=p.evaluate('''()=>{const t=document.querySelector('.album-title'),s=t.firstElementChild,a=document.querySelector('.hero-info .artist-name'),m=document.querySelector('.hero-info .meta');return {tw:t.getBoundingClientRect().width,sw:s.getBoundingClientRect().width,aw:document.querySelector('.hero-info').getBoundingClientRect().width,ts:parseFloat(getComputedStyle(t).fontSize),as:parseFloat(getComputedStyle(a).fontSize),ws:getComputedStyle(s).whiteSpace,meta:getComputedStyle(m).fontSize}}''')
            assert info['ts']>info['as'] and info['as']<=info['ts']*.81 and info['sw']<=info['tw']+.5 and abs(info['tw']-info['aw'])<=1 and info['ws']=='nowrap' and info['meta']=='14px',info
            if long_title and expected_title in p.locator('.album-title').inner_text():assert info['sw']>=info['tw']*.97,info
        seen=set()
        for sig in ('neutral','balanced','vshape'):
            p.locator(f'[data-audio-signature="{sig}"]').click()
            for b in p.locator('#audio-gear-grid [data-audio-gear]').all():
                model=b.get_attribute('data-audio-gear');seen.add(model)
                img=b.locator('img');img.scroll_into_view_if_needed();img.evaluate('(i)=>i.decode()');assert img.evaluate('(i)=>i.naturalWidth>0');check_square(img);check_photo(img,model)
                b.click();mi=p.locator('#audio-gear-head img');mi.evaluate('(i)=>i.decode()');check_photo(mi,model);check_square(mi);p.keyboard.press('Escape')
        assert len(seen)==12
        p.locator('[data-audio-signature="balanced"]').click();assert p.locator('#audio-gear-grid [data-audio-gear]').count()==4;p.locator('[data-audio-type="iem"]').click();assert p.locator('#audio-gear-grid [data-audio-gear]').count()==2;p.locator('#audio-gear-grid [data-audio-gear]').first.click();assert p.locator('#audio-gear-dialog').evaluate('(d)=>d.open');p.keyboard.press('Escape');assert not p.locator('#audio-gear-dialog').evaluate('(d)=>d.open')
        # Manage the real modal; the main page must never expose the unrevealed album.
        assert p.locator('.audio-empty').count()==1
        p.locator('#audio-collection-open').click()
        search=p.locator('#audio-collection-search')
        def add_model(query,id):
            search.fill(query);p.locator(f'[data-add-gear="{id}"]').click()
            assert p.locator(f'[data-owned-detail="{id}"]').count()==1
        add_model('Truthear Zero RED','zero-red');add_model('FiiO JT1','jt1');add_model('Moondrop KATO','moondrop-kato')
        assert 'Por caracterizar' in p.locator('#audio-owned-grid').inner_text()
        search.fill('Truthear Zero RED');assert p.locator('[data-add-gear="zero-red"]').is_disabled()
        p.locator('[data-remove-gear="moondrop-kato"]').click()
        assert p.locator('[data-owned-detail="moondrop-kato"]').count()==0
        p.locator('[data-owned-detail="jt1"]').click();assert p.locator('#audio-gear-dialog').evaluate('(d)=>d.open');p.keyboard.press('Escape')
        assert p.locator('#audio-collection-dialog').evaluate('(d)=>d.open')
        p.locator('#close-audio-collection').click()
        assert p.evaluate("JSON.parse(localStorage.getItem('needle.personal.v1')).collection['zero-red']")
        assert expected_title not in p.locator('#main').inner_text()
        p.locator('.audio-glossary-button').click();assert p.locator('.audio-glossary').is_visible()
        p.locator('#sync-open').click()
        p.locator('#import').set_input_files({'name':'test-backup.json','mimeType':'application/json','buffer':b'{"collection":{"hexa":true,"jt1":false}}'})
        p.wait_for_function("JSON.parse(localStorage.getItem('needle.personal.v1')).collection.hexa===true")
        assert p.evaluate("JSON.parse(localStorage.getItem('needle.personal.v1')).collection.jt1===false")
        # Preserve the headphone for the existing navigation test.
        p.evaluate("personal.collection.jt1=true;save()")
        p.keyboard.press('Escape')

        p.evaluate('''([d,o])=>{personal=clean({revealed:{[d]:'lex'},albums:{jazz:{favorite:true,heard:true,rating:4}},collection:personal.collection});localStorage.setItem('needle.personal.v1',JSON.stringify(personal));location.hash='today'}''',[today,old]);p.locator('#audio-listen').wait_for();check_title();assert p.locator('#audio-listen svg').count()==1;assert p.locator('#audio-listen').inner_text()=='Como disfrutar deste disco';assert p.locator('#audio-listen').evaluate('(b)=>getComputedStyle(b).fontSize')=='14px';assert p.locator('#share-open').count()==1;assert p.locator('#share-open').bounding_box()['y'] < p.locator('#audio-listen').bounding_box()['y'];assert '3148' not in p.locator('#main').inner_text();assert '294 ouvintes' not in p.locator('#main').inner_text();p.locator('#audio-listen').click();p.locator('.audio-rec-grid').wait_for();assert expected_title in p.locator('#audio-rec-title').inner_text();assert p.locator('.audio-rec-grid [data-audio-gear]').count()==2;assert p.locator('.audio-rec-grid .audio-vector').count()==0;assert p.locator('.audio-rec-grid img').count()==2;p.locator('#audio-back').click();p.locator('#audio-listen').wait_for();p.locator('[data-tab="history"]').click();p.locator('.list-item').filter(has_text='Kind of Blue').click();p.locator('#audio-listen').click();p.locator('.audio-rec-grid').wait_for();assert 'Kind of Blue' in p.locator('#audio-rec-title').inner_text();p.locator('#audio-back').click();p.locator('.album-title').wait_for();assert 'Kind of Blue' in p.locator('.album-title').inner_text();check_title();p.locator('[data-tab="audiofilia"]').click();p.locator('.audio-page').wait_for();assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1');assert not errors,errors
        print(f'PASS {w}x{h} DPR {dpr}: no leak, filters, modal, today/history/back, share position, no counts, square cover, title hierarchy, no horizontal overflow',flush=True)
        if w==1920:p.screenshot(path='/tmp/needle-audio-desktop.png',full_page=True)
        if w==390:p.screenshot(path='/tmp/needle-audio-mobile.png',full_page=True)
        c.close()
    browser.close()
