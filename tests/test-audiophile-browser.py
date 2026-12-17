"""Chromium acceptance with simulated fetches; never accesses production."""
from pathlib import Path
import re, datetime as dt
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright
site=Path(__file__).resolve().parents[1]/'site'
today=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date().isoformat()
old='2026-01-01'
albums=[{'id':'lex','artist':'Lex Walton','title':'ULTIMATE LOVE FOREVER','date':'2026-08-26','kind':'recent','genre':'Noise pop','comment':'Guitarras e vozes.'},{'id':'jazz','artist':'Miles Davis','title':'Kind of Blue','date':'1959-08-17','kind':'classic','genre':'Jazz'}]
core={'lex':{'fields':{'label':'Sub Pop Records'},'listenbrainz':{'source':'https://listenbrainz.org/album/example','listens':3148,'listeners':294,'tags':['noise pop']}}}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w,h in [(1920,1080),(1366,768),(390,844),(320,640)]:
        c=browser.new_context(viewport={'width':w,'height':h},service_workers='block',reduced_motion='reduce')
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
        p.locator('.audio-page').wait_for(timeout=5000);assert 'Revela o álbum de hoje' in p.locator('#main').inner_text();assert 'ULTIMATE LOVE FOREVER' not in p.locator('#main').inner_text()
        assert 'Curvas ilustrativas' not in p.locator('#main').inner_text()
        seen=set()
        for sig in ('neutral','balanced','vshape'):
            p.locator(f'[data-audio-signature="{sig}"]').click()
            for b in p.locator('#audio-gear-grid [data-audio-gear]').all():
                model=b.get_attribute('data-audio-gear');seen.add(model)
                img=b.locator('img');img.scroll_into_view_if_needed();img.evaluate('(i)=>i.decode()');assert img.evaluate('(i)=>i.naturalWidth>0');assert img.get_attribute('src')==f'./audio-gear/{model}.webp?v=0.5.1'
                b.click();mi=p.locator('#audio-gear-head img');mi.evaluate('(i)=>i.decode()');assert mi.get_attribute('src')==img.get_attribute('src');assert mi.evaluate('(i)=>i.naturalWidth>0');p.keyboard.press('Escape')
        assert len(seen)==12
        p.locator('[data-audio-signature="balanced"]').click();assert p.locator('#audio-gear-grid [data-audio-gear]').count()==4;p.locator('[data-audio-type="iem"]').click();assert p.locator('#audio-gear-grid [data-audio-gear]').count()==2;p.locator('#audio-gear-grid [data-audio-gear]').first.click();assert p.locator('#audio-gear-dialog').evaluate('(d)=>d.open');p.keyboard.press('Escape');assert not p.locator('#audio-gear-dialog').evaluate('(d)=>d.open')
        p.evaluate('''([d,o])=>{personal=clean({revealed:{[d]:'lex'},albums:{jazz:{favorite:true,heard:true,rating:4}}});localStorage.setItem('needle.personal.v1',JSON.stringify(personal));location.hash='today'}''',[today,old]);p.locator('#audio-listen').wait_for();assert p.locator('#audio-listen svg').count()==1;assert p.locator('#audio-listen').inner_text()=='Como ouvir este disco';assert p.locator('#audio-listen').evaluate('(b)=>getComputedStyle(b).fontSize')=='14px';assert p.locator('#share-open').count()==1;assert p.locator('#share-open').bounding_box()['y'] < p.locator('#audio-listen').bounding_box()['y'];assert '3148' not in p.locator('#main').inner_text();assert '294 ouvintes' not in p.locator('#main').inner_text();p.locator('#audio-listen').click();p.locator('.audio-rec-grid').wait_for();assert 'ULTIMATE LOVE FOREVER' in p.locator('#audio-rec-title').inner_text();assert p.locator('.audio-rec-grid [data-audio-gear]').count()==2;assert p.locator('.audio-rec-grid img').count()==2;p.locator('#audio-back').click();p.locator('#audio-listen').wait_for();p.locator('[data-tab="history"]').click();p.locator('.list-item').filter(has_text='Kind of Blue').click();p.locator('#audio-listen').click();p.locator('.audio-rec-grid').wait_for();assert 'Kind of Blue' in p.locator('#audio-rec-title').inner_text();p.locator('#audio-back').click();p.locator('.album-title').wait_for();assert 'Kind of Blue' in p.locator('.album-title').inner_text();p.locator('[data-tab="audiofilia"]').click();p.locator('.audio-page').wait_for();assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1');assert not errors,errors
        print(f'PASS {w}x{h}: no leak, filters, modal, today/history/back, share position, no counts, no horizontal overflow',flush=True)
        if w==1920:p.screenshot(path='/tmp/needle-audio-desktop.png',full_page=True)
        if w==390:p.screenshot(path='/tmp/needle-audio-mobile.png',full_page=True)
        c.close()
    browser.close()
