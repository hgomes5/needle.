"""Optional Chromium integration test; requires playwright and Chromium. Uses simulated network."""
import io,json,sys,datetime as dt,re,base64
from pathlib import Path
from urllib.parse import urlparse
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
from zoneinfo import ZoneInfo
site=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'site'
fixture=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parents[1]/'site'
now=dt.datetime.now(ZoneInfo('Europe/Lisbon')).date().isoformat()
a={'id':'test-vinyl','artist':'Test Artist','title':'Test Album','mbid':'2887c475-3320-4666-8374-54d8b6376909','date':'2026-01-01','kind':'classic','genre':'Jazz','cover':'https://needle.test/cover.png','comment':'Teste','color':'#536b5f','type':'Estúdio'}
url='https://assets.fanart.tv/fanart/music/test.png';art={'art':{a['id']:{'provider':'fanart','url':url,'source':url,'credit':'Fanart.tv','mbid':a['mbid']}}}
im=Image.new('RGBA',(600,600),(0,0,0,0));ImageDraw.Draw(im).ellipse((3,3,597,597),fill='red');buf=io.BytesIO();im.save(buf,'PNG');disk=buf.getvalue();buf=io.BytesIO();Image.new('RGB',(600,600),'green').save(buf,'PNG');cover=buf.getvalue()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for w,h,fail,cropped in ([(390,844,False,True)] if '--mobile-crop' in sys.argv else [(1440,900,False,False),(390,844,False,False),(390,844,True,False),(1440,900,False,True),(390,844,False,True)]):
  if cropped:
   from test_vinyl_geometry import photo
   from vinyl_geometry import inspect_record
   disk=photo();art['art'][a['id']]['crop']=inspect_record(disk)['crop']
  else:art['art'][a['id']].pop('crop',None)
  ctx=b.new_context(viewport={'width':w,'height':h},service_workers='block',has_touch=w<500);page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.route('**/*',lambda r:r.abort())
  html=re.sub(r'<script[^>]*></script>|<link[^>]*>','',(site/'index.html').read_text())
  page.set_content(html,wait_until='domcontentloaded');page.add_style_tag(content=(site/'style.css').read_text())
  page.evaluate("""({a,now,art,url,disk,cover,fail})=>{const store=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)}});window.fetch=async (u)=>{u=String(u);return u.endsWith('/catalog.json')?new Response(JSON.stringify([a])):u.endsWith('/agenda.json')?new Response(JSON.stringify({[now]:{id:a.id,kind:a.kind}})):u.endsWith('/vinyl-art/index.json')?new Response(JSON.stringify(art)):new Response('',{status:404})};const orig=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');Object.defineProperty(HTMLImageElement.prototype,'src',{get:orig.get,set:function(v){return orig.set.call(this,v===url?(fail?'data:image/png;base64,invalid':disk):v===a.cover?cover:v)}})}""",{'a':a,'now':now,'art':art,'url':url,'disk':('data:image/jpeg;base64,' if cropped else 'data:image/png;base64,')+base64.b64encode(disk).decode(),'cover':'data:image/png;base64,'+base64.b64encode(cover).decode(),'fail':fail})
  for name in ('wrapped-share.js','cover-motion.js','reveal-preview.js','native-links.js','source-links.js','vinyl-art.js','app.js'):
   f=site/name
   if not f.is_file():f=fixture/name
   page.add_script_tag(content=f.read_text())
  page.locator('#reveal').wait_for(timeout=7000);page.wait_for_timeout(250);page.locator('#reveal').click();page.locator('.daily-reveal-stage.is-waiting').wait_for(timeout=6500)
  assert page.locator('.authentic-vinyl-image').count()==(0 if fail else 1)
  if cropped:
   assert page.locator('.authentic-vinyl-crop').count()==1
   box=page.locator('.authentic-vinyl-crop').bounding_box();img=page.locator('.authentic-vinyl-image').bounding_box()
   assert abs(box['width']-box['height'])<2 and abs(img['width']/img['height']-900/720)<.02
  if not fail:
   assert page.locator('.reveal-label').evaluate('(e)=>getComputedStyle(e).opacity')=='0';assert 'Fanart.tv' in page.locator('.vinyl-edition-note').inner_text()
  page.locator('.reveal-continue').click();page.locator('.daily-reveal-stage').wait_for(state='detached',timeout=6500);assert page.locator('.album-title').inner_text()=='Test Album';assert not errors,errors
  print(f'{w}x{h} {"fallback" if fail else "cropped photo" if cropped else "authentic disk"}: PASS',flush=True);ctx.close()
 b.close()
