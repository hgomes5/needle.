"""Licensed portraits and evidence-based listening notes."""
import json, re, unicodedata, urllib.parse as u
from html.parser import HTMLParser

class Plain(HTMLParser):
 def __init__(self):super().__init__();self.parts=[]
 def handle_data(self,data):self.parts.append(data)
def plain(s):
 p=Plain();p.feed(s or '');return ' '.join(' '.join(p.parts).split())
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',str(s).casefold()) if c.isalnum())
def api(fetch,host,params):return json.loads(fetch(host+'?'+u.urlencode(params)))
def wikidata(fetch,q):return json.loads(fetch('https://www.wikidata.org/wiki/Special:EntityData/'+q+'.json'))['entities'][q]
def portrait(entity,fetch):
 for claim in entity.get('claims',{}).get('P18',[]):
  filename=claim.get('mainsnak',{}).get('datavalue',{}).get('value')
  if not isinstance(filename,str):continue
  pages=api(fetch,'https://commons.wikimedia.org/w/api.php',{'action':'query','titles':'File:'+filename,'prop':'imageinfo','iiprop':'url|extmetadata|mime','iiurlwidth':480,'format':'json','formatversion':2})['query']['pages']
  for page in pages:
   for info in page.get('imageinfo',[]):
    m=info.get('extmetadata',{});val=lambda k:plain(m.get(k,{}).get('value',''));lic=val('LicenseShortName');author=val('Artist');licurl=val('LicenseUrl');url=info.get('thumburl') or info.get('url','');source=info.get('descriptionurl','')
    if not re.fullmatch(r'CC BY(?:-SA)? (?:[1-4]\.0|2\.5)|CC0(?: 1\.0)?|Public domain|PDM',lic,re.I):continue
    if not url.startswith('https://upload.wikimedia.org/') or not source.startswith('https://commons.wikimedia.org/') or not info.get('mime','').startswith('image/'):continue
    if lic.upper().startswith('CC BY') and (not author or not licurl.startswith('https://')):continue
    return {'url':url,'original_url':info.get('url','') if info.get('url','').startswith('https://upload.wikimedia.org/') else url,'source':source,'author':author,'license':lic,'license_url':licurl}
 return None

def wiki_extract(fetch,url,sentences=3):
 x=u.urlparse(url);host=x.hostname
 if host not in ('pt.wikipedia.org','en.wikipedia.org') or not x.path.startswith('/wiki/'):return ''
 p=api(fetch,'https://'+host+'/w/api.php',{'action':'query','prop':'extracts','exintro':1,'explaintext':1,'exsentences':sentences,'format':'json','formatversion':2,'redirects':1,'titles':u.unquote(x.path[6:]).replace('_',' ')})['query']['pages'][0]
 return (p.get('extract') or '').strip()[:900]

def album_context(a,g,fetch):
 urls=[r.get('url',{}).get('resource','') for r in g.get('relations',[])]
 for url in urls:
  m=re.fullmatch(r'https://www.wikidata.org/wiki/(Q\d+)',url)
  if m:
   d=wikidata(fetch,m[1]);sl=d.get('sitelinks',{});url=(sl.get('ptwiki') or sl.get('enwiki') or {}).get('url','')
   if url:urls.append(url)
 for url in sorted(set(urls),key=lambda x:('pt.wikipedia.org' not in x,x)):
  if u.urlparse(url).hostname in ('pt.wikipedia.org','en.wikipedia.org'):
   text=wiki_extract(fetch,url)
   if text:
    a['album_context']=text;a['context_source']=url;return

def listening_note(a):
 # A factual, album-specific guide, not a purported review or invented sonic description.
 if not a.get('comment_auto'):return
 title=a['title'];artist=a['artist'];genre=a.get('genre');tracks=a.get('sample_tracks') or [];source=a.get('source') or 'seleção editorial';parts=[f'«{title}», de {artist}, integra a seleção {source}.']
 if genre:parts.append(f'Uma oportunidade para explorar {genre}.')
 if len(tracks)>=2:parts.append(f'Começa por «{tracks[0]}» e compara a sua abordagem com «{tracks[1]}»; ouve depois o disco na ordem original.')
 elif a.get('type')=='Ao vivo':parts.append('Presta atenção à interação entre os músicos e à resposta do público.')
 else:parts.append('Ouve a sequência completa antes de escolher uma faixa favorita.')
 if a.get('producers'):parts.append(f'A produção creditada é de {a["producers"]}.')
 a['comment']=' '.join(parts);a['comment_mode']='Guia de escuta automático · baseado nos créditos e seleção editorial'

