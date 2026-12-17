"""Browser regression for sharing today/history/favorites, preview size and glossary."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
import datetime as dt,re
from zoneinfo import ZoneInfo
site=Path(__file__).resolve().parents[1]/'site'
today=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date(); yesterday=(today-dt.timedelta(days=1)).isoformat();today=today.isoformat()
albums=[dict(id='new',artist='Artist A',title='Today album',date='2026-08-26',kind='recent',genre='Noise pop',cover='https://needle.test/test-cover.webp'),dict(id='old',artist='Artist B',title='Previous album',date='1988-01-01',kind='classic',genre='Hip hop',cover='https://needle.test/test-cover.webp')]
html=re.sub(r'<script[^>]*></script>|<link[^>]*>','',(site/'index.html').read_text()).replace('<head>','<head><base href="https://needle.test/">')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 for w,h in [(1920,1080),(390,844),(320,640)]:
  p=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce');errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
  def route(r):
   if urlparse(r.request.url).path=="/":return r.fulfill(body=html,content_type="text/html")
   if urlparse(r.request.url).path=='/test-cover.webp':return r.fulfill(path=site/'audio-gear/hexa-512.webp',content_type='image/webp',headers={'Access-Control-Allow-Origin':'*'})
   r.abort()
  p.route('**/*',route);p.set_content(html);p.add_style_tag(content=(site/'style.css').read_text());p.add_style_tag(content=(site/'audiophile.css').read_text())
  p.evaluate('''({albums,today,yesterday})=>{const store=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)}});localStorage.setItem('needle.personal.v1',JSON.stringify({revealed:{[today]:'new',[yesterday]:'old'},albums:{old:{favorite:true}}}));window.fetch=async u=>{u=String(u);return u.endsWith('/catalog.json')?new Response(JSON.stringify(albums)):u.endsWith('/agenda.json')?new Response(JSON.stringify({[today]:{id:'new'},[yesterday]:{id:'old'}})):new Response('',{status:404})};location.hash='today';window.canvasWords=[];const fill=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(t,...a){window.canvasWords.push(String(t));return fill.call(this,t,...a)}}''',dict(albums=albums,today=today,yesterday=yesterday))
  for name in ['wrapped-share.js','native-links.js','sync-core.js','audiophile.js','audiophile-ui.js','app.js']:p.add_script_tag(content=(site/name).read_text())
  p.locator('#share-open').wait_for(timeout=5000)
  for current,tab in [(True,'today'),(False,'history'),(False,'favorites')]:
   if tab!='today':
    p.evaluate('(tab)=>location.hash=tab',tab);p.locator('.collection').wait_for()
    if tab=='favorites' and p.locator('[data-date="'+yesterday+'"]').count()==0:raise AssertionError('Favorite missing')
    p.locator('[data-date="'+yesterday+'"]').click()
   p.evaluate('window.canvasWords=[]');p.locator('#share-open').click();p.locator('#share-preview img').wait_for(timeout=10000);p.locator('#share-preview img').evaluate('i=>i.decode()');p.wait_for_function("document.querySelector('#share-preview').dataset.imageState==='ready'")
   assert p.evaluate("canvasWords.includes('álbum do dia')")==current
   assert p.evaluate("shareText.includes('Álbum do dia')")==current
   assert p.evaluate("shareTitle.includes('Álbum do dia')")==current
   assert p.locator('#share-title').inner_text()==('O álbum do dia.' if current else 'Partilhar o álbum.')
   a=p.locator('#share-preview').bounding_box();i=p.locator('#share-preview img').bounding_box();assert abs(a['width']-i['width'])<.6 and abs(a['height']-i['height'])<.6,(a,i)
   assert p.locator('#share-download').is_visible();p.locator('#close-share').click();p.locator('#share-dialog').wait_for(state='hidden')
   if current:p.locator('#favorite').click();p.locator('#favorite').click() # leave today's status unchanged
   if tab=='history':p.locator('#favorite').click() if p.locator('#favorite').get_attribute('aria-pressed')=='false' else None
  p.evaluate("location.hash='audiofilia'");p.locator('.audio-page').wait_for();assert p.locator('.audio-signature-heading h3').inner_text()=='Assinaturas sonoras';p.locator('.audio-signature-heading .audio-glossary-button').click();assert p.locator('.audio-glossary').is_visible();p.locator('.audio-glossary-button').click();assert not p.locator('.audio-glossary').is_visible()
  assert not errors,errors;print('PASS share and glossary',w,h,flush=True);p.close()
 b.close()
