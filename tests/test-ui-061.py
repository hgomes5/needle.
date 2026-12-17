"""UI regression with simulated network; run from a complete checkout with Chromium and Playwright."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
import re,datetime as dt
from zoneinfo import ZoneInfo
site=Path(__file__).resolve().parents[1]/'site'; today=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date().isoformat()
albums=[dict(id='lex',artist='Lex Walton',title='ULTIMATE LOVE FOREVER',date='2026-08-26',kind='recent',genre='Noise pop',cover='https://needle.test/test-cover.webp',artist_profiles=[dict(name='Lex Walton',photo={'url':'https://needle.test/test-cover.webp'})])]
html=re.sub(r'<script[^>]*></script>|<link[^>]*>','',(site/'index.html').read_text()).replace('<head>','<head><base href="https://needle.test/">')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 for w,h in [(1920,1080),(390,844),(320,640)]:
  p=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce');errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
  def route(r):
   u=urlparse(r.request.url)
   if u.path.startswith('/audio-gear/') and (site/'audio-gear'/Path(u.path).name).exists():return r.fulfill(path=site/'audio-gear'/Path(u.path).name,content_type='image/webp')
   if u.path=='/test-cover.webp':return r.fulfill(path=site/'audio-gear/hexa-512.webp',content_type='image/webp')
   r.abort()
  p.route('**/*',route);p.set_content(html);p.add_style_tag(content=(site/'style.css').read_text());p.add_style_tag(content=(site/'audiophile.css').read_text())
  p.evaluate('''({albums,today})=>{const store=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)}});localStorage.setItem('needle.personal.v1',JSON.stringify({revealed:{[today]:'lex'},collection:{'hexa':true,'jt1':true,'moondrop-kato':true}}));window.fetch=async u=>{u=String(u);return u.endsWith('/catalog.json')?new Response(JSON.stringify(albums)):u.endsWith('/agenda.json')?new Response(JSON.stringify({[today]:{id:'lex'}})):new Response('',{status:404})};location.hash='audiofilia'}''',dict(albums=albums,today=today))
  for name in ['wrapped-share.js','native-links.js','sync-core.js','audiophile.js','audiophile-ui.js','app.js']:p.add_script_tag(content=(site/name).read_text())
  p.locator('.audio-page').wait_for(timeout=5000)
  assert p.locator('#audio-explore-title').inner_text()=='O meu próximo equipamento'
  assert p.locator('h3.audio-proposals-title').all_text_contents()==['Assinaturas sonoras','Propostas de equipamentos']
  assert p.locator('.audio-rec-grid img').count()==2
  p.locator('#audio-collection-open').click();d=p.locator('#audio-collection-dialog');assert d.is_visible();assert 'Adiciona os equipamentos com fios' not in d.inner_text()
  for id in ['hexa','jt1']:p.locator(f'[data-owned-detail="{id}"] img').evaluate('i=>i.decode()');assert p.locator(f'[data-owned-detail="{id}"] .needle-image-slot').get_attribute('data-image-state')=='ready'
  assert p.locator('[data-owned-detail="moondrop-kato"] .audio-vector').count()==1
  # Blank internal padding must not close; external click must close.
  for id in p.locator('dialog').evaluate_all('ds=>ds.map(d=>d.id)'):
   if id!='audio-collection-dialog':p.evaluate('(id)=>openModal(document.getElementById(id))',id)
   dialog=p.locator('#'+id);r=dialog.bounding_box();p.mouse.click(r['x']+8,r['y']+r['height']/2);assert dialog.evaluate('d=>d.open'),id
   p.mouse.move(r['x']+8,r['y']+r['height']/2);p.mouse.down();p.mouse.move(2,2);p.mouse.up();assert dialog.evaluate('d=>d.open'),id
   p.mouse.click(2,2);assert not dialog.evaluate('d=>d.open'),id
  p.locator('#audio-collection-open').click();p.locator('[data-owned-detail="hexa"]').click();p.locator('#audio-gear-head img').evaluate('i=>i.decode()');p.locator('#close-audio-gear').click();assert d.is_visible();p.locator('#close-audio-collection').click()
  p.evaluate("location.hash='today'");p.locator('#audio-listen').wait_for();assert p.locator('#audio-listen').inner_text()=='Como disfrutar deste disco'
  rect=p.evaluate('''()=>{let a=document.querySelector('#share-open').getBoundingClientRect(),b=document.querySelector('#audio-listen').getBoundingClientRect(),c=document.querySelector('.personal').getBoundingClientRect();return [a.bottom,(b.top+b.bottom)/2,c.top]}''');assert abs(rect[1]-(rect[0]+rect[2])/2)<1,rect
  assert p.locator('footer #sources-open').count()==1
  f=p.locator('footer').bounding_box();s=p.locator('#sources-open').bounding_box();assert abs(f['x']+f['width']/2-s['x']-s['width']/2)<1,(f,s)
  # Controlled loading and error states (no production access)
  p.evaluate('''()=>{const el=document.createElement('div');el.className='needle-image-slot';el.style.cssText='width:100px;height:100px';el.innerHTML='<img>';document.body.append(el);el.id='test-slot'}''');p.wait_for_function("document.querySelector('#test-slot').dataset.imageState==='loading'");assert p.locator('#test-slot').evaluate("el=>getComputedStyle(el,'::before').content")=='"n."'
  p.evaluate("document.querySelector('#test-slot img').src='https://needle.test/missing.webp'");p.wait_for_function("document.querySelector('#test-slot').dataset.imageState==='unavailable'")
  p.evaluate("document.querySelector('#test-slot img').src='https://needle.test/test-cover.webp'");p.wait_for_function("document.querySelector('#test-slot').dataset.imageState==='ready'")
  assert not errors,errors
  print('PASS',w,h,flush=True);p.close()
 b.close()
