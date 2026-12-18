"""Visual/navigation regression in a complete checkout (Chromium + Playwright).
The catalog, local state and covers are fixtures; no real user data is written.
Run with CHROMIUM_PATH=/path/to/chromium python tests/test-interface-063.py.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
import datetime as dt, os, re
from zoneinfo import ZoneInfo
site=Path(__file__).resolve().parents[1]/'site'
today=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date()
dates=[(today-dt.timedelta(days=i)).isoformat() for i in range(5)]
today=dates[0]
albums=[dict(id=str(i),title=t,artist=a,genre=g,date='2020-07-12',kind='recent' if i==0 else 'classic',duration='37 min 38 s',cover='https://needle.test/test-cover.webp',color='#8c6b4c',label='Test label',studio='Test studio',comment='Um álbum para ouvir com atenção aos detalhes das vozes e instrumentos.') for i,(t,a,g) in enumerate([('Able Baker','Able Baker',''),('Árvore','Artist A','folk'),('Blue','Joni Mitchell','jazz'),('Quiet City','Artist C','ambient'),('Night Vision','Artist D','rock')])]
agenda={d:{'id':a['id']} for d,a in zip(dates,albums)}
personal={'revealed':{d:a['id'] for d,a in zip(dates,albums)},'albums':{'0':{'heard':True,'rating':5},'1':{'favorite':True,'rating':2},'2':{'favorite':True,'rating':4.5},'3':{'favorite':True},'4':{'heard':True,'rating':3}},'collection':{'hexa':True,'jt1':True,'moondrop-kato':True}}
html=re.sub(r'<script[^>]*>.*?</script>|<link[^>]*>','',(site/'index.html').read_text(),flags=re.S).replace('<head>','<head><base href="https://needle.test/">')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
 for width,height in [(1920,1080),(1344,756),(390,844),(320,640)]:
  p=b.new_page(viewport={'width':width,'height':height});errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
  def route(r):
   u=urlparse(r.request.url)
   if u.path=='/test-cover.webp':return r.fulfill(path=site/'audio-gear/hexa-512.webp',content_type='image/webp',headers={'Access-Control-Allow-Origin':'*'})
   if u.path.startswith('/audio-gear/') and (site/'audio-gear'/Path(u.path).name).exists():return r.fulfill(path=site/'audio-gear'/Path(u.path).name,content_type='image/webp')
   r.abort()
  p.route('**/*',route);p.set_content(html);p.add_style_tag(content=(site/'style.css').read_text());p.add_style_tag(content=(site/'audiophile.css').read_text())
  p.evaluate('''({albums,agenda,personal})=>{const store=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)}});localStorage.setItem('needle.personal.v1',JSON.stringify(personal));window.fetch=async u=>{u=String(u);if(u.endsWith('/catalog.json')||u.endsWith('/agenda.json')){await new Promise(r=>setTimeout(r,700));return new Response(JSON.stringify(u.endsWith('/catalog.json')?albums:agenda))}return new Response('',{status:404})}}''',dict(albums=albums,agenda=agenda,personal=personal))
  for js in ['wrapped-share.js','native-links.js','sync-core.js','audiophile.js','audiophile-ui.js','app.js']:p.add_script_tag(content=(site/js).read_text())
  p.evaluate("location.hash='history';location.hash='today'")
  assert p.locator('.loading').count()==1
  assert p.locator('#reveal').count()==0
  p.locator('.album-layout').wait_for()
  def no_overflow():
   assert p.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 2'), (width,height,p.url)
  assert p.locator('.hero-cover .art').count()==1
  assert p.locator('.recent-record').count()==4
  assert p.locator('.album-detail-card').count()==2
  assert p.locator('.daily-return').is_visible()
  assert p.locator('#audio-listen').evaluate("e=>!!e.closest('.personal')")
  assert p.locator('#share-open').is_visible()
  assert p.locator('.album-title').evaluate("e=>e.firstElementChild.getBoundingClientRect().width <= e.getBoundingClientRect().width+1")
  no_overflow()
  # Reference geometry: the centre of the album matches the available space;
  # the physical record is always the exact same DOM element.
  assert p.locator('.brand-mark').count()==0
  if width>=1000 and not p.locator('main').evaluate("e=>e.classList.contains('album-overflow')"):
   assert p.evaluate("""()=>{const h=document.querySelector('.top').getBoundingClientRect(),f=document.querySelector('footer').getBoundingClientRect(),a=document.querySelector('.album-layout').getBoundingClientRect();return Math.abs((a.top-h.bottom)-(f.top-a.bottom))<2}""")
  p.locator('[data-hero-art]').scroll_into_view_if_needed()
  p.evaluate("window.originalDisc=document.querySelector('.hero-vinyl-record')")
  home=p.locator('.hero-vinyl-record').bounding_box()
  cover=p.locator('[data-hero-art]').bounding_box()
  assert abs(home['y']+home['height']/2-cover['y']-cover['height']/2)<1
  p.locator('[data-hero-art]').click()
  p.wait_for_function("""()=>{const d=document.querySelector('.hero-vinyl-record'),r=d.getBoundingClientRect();return d===window.originalDisc&&d.getAnimations().length===0&&Math.abs(r.x+r.width/2-innerWidth/2)<2&&Math.abs(r.y+r.height/2-innerHeight/2)<2}""",timeout=5000)
  assert p.locator('.hero-vinyl-record').evaluate("e=>getComputedStyle(e).opacity")== '1'
  p.keyboard.press('Escape')
  # At intermediate return time there must be only the original disc and no
  # opacity hand-off. The cover may progressively occlude the moving disc.
  p.wait_for_function("document.documentElement.classList.contains('vinyl-recall-returning')")
  assert p.evaluate("document.querySelector('.hero-vinyl-record')===window.originalDisc")
  assert p.locator('main').evaluate("e=>getComputedStyle(e).opacity")=='1'
  p.locator('.vinyl-recall-stage').wait_for(state='detached')
  end=p.locator('.hero-vinyl-record').bounding_box()
  assert all(abs(home[k]-end[k])<2 for k in ('x','y','width','height')),(home,end)
  assert p.evaluate("document.querySelector('.hero-vinyl-record')===window.originalDisc")
  p.locator('.recent-record').first.click();p.wait_for_function("location.hash==='#history'&&!!document.querySelector('#back')");assert p.locator('.album-title').inner_text()=='Árvore';assert p.locator('#share-open').is_visible();assert p.locator('.daily-return').count()==0
  p.locator('[data-tab="favorites"]').click();p.locator('.favorites-page').wait_for()
  assert p.locator('.collection-grid').count()==1
  def order():return p.locator('#collection-list [data-date]').evaluate_all('els=>els.map(x=>x.dataset.date)')
  assert order()==dates[1:4]
  p.locator('[data-favorite-order="rating"]').click();assert order()==[dates[2],dates[1],dates[3]]
  p.locator('[data-favorite-order="date"]').click();assert order()==dates[1:4]
  p.locator('[data-favorite-order="date"]').click();assert order()==dates[1:4][::-1]
  p.locator('#favorite-search').fill('arvore');assert order()==[dates[1]]
  p.locator('#favorite-search').fill('no match');assert p.locator('#collection-list .empty').is_visible()
  p.locator('#favorite-search').fill('');p.locator('[data-favorite-order="all"]').click();assert order()==dates[1:4]
  p.locator('[data-view="list"]').click();assert p.locator('.collection-grid').count()==0
  p.locator('[data-view="grid"]').click();assert p.locator('.collection-grid').count()==1
  no_overflow()
  p.locator('#favorite-add').click();p.locator('.history-page').wait_for()
  assert p.locator('.history-rating').first.evaluate("e=>getComputedStyle(e).color")=='rgb(228, 183, 130)'
  p.locator('[data-tab="audiofilia"]').click();p.locator('.audio-page').wait_for()
  body=p.locator('.audio-page').inner_text()
  assert all(t not in body for t in ['THE LISTENING EXPERIENCE','Sem informação musical suficiente','Alguns equipamentos da coleção ainda','Uma seleção acessível'])
  rec=p.locator('.audio-rec-grid .audio-gear')
  assert rec.count()==2
  border=rec.first.evaluate('el=>getComputedStyle(el).borderTopColor')
  gold=p.locator('.audio-signature[aria-pressed=true]').evaluate('el=>getComputedStyle(el).borderTopColor')
  assert border==rec.nth(1).evaluate('el=>getComputedStyle(el).borderTopColor') and border!=gold
  assert p.locator('#audio-collection-open').evaluate('el=>getComputedStyle(el).borderTopColor')==gold
  p.locator('#audio-collection-open').click();assert p.locator('#audio-collection-dialog').is_visible();assert p.locator('#audio-collection-dialog').evaluate('e=>getComputedStyle(e).backgroundColor')=='rgb(25, 26, 29)';p.locator('#close-audio-collection').click();p.locator('#audio-collection-dialog').wait_for(state='hidden')
  no_overflow()
  p.locator('[data-tab="wrapped"]').click();p.locator('.recap').wait_for();assert p.locator('.recap-stat').count()==5;assert p.locator('.recap-grid section').count()==4
  p.locator('[data-mode="year"]').click();assert p.locator('#recap-month').count()==0
  p.locator('[data-mode="month"]').click();assert p.locator('#recap-month').count()==1
  no_overflow()
  assert not errors,errors
  print('PASS UI',width,height,flush=True)
  p.close()
 b.close()
