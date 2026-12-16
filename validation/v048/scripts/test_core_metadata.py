import datetime as dt, json, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import core_metadata as m
G='9ee2c3f0-cc27-40ed-bb62-40c23732adc0'; A='b6799f5e-77dc-456a-b456-9177b92b195c'; R='32601ce6-7cc4-4025-812a-b220be28c5c7'; R2='11111111-2222-3333-4444-555555555555'
ALBUM={'id':'catalog-lex','artist':'Lex Walton','title':'ULTIMATE LOVE FOREVER','date':'2026-08-26'}
ART={'id':A,'name':'Lex Walton'}; CREDIT=[{'artist':ART,'name':'Lex Walton','joinphrase':''}]
GROUP={'id':G,'title':ALBUM['title'],'artist-credit':CREDIT,'first-release-date':'2026-08-26','releases':[{'id':R,'title':ALBUM['title'],'status':'Official','date':'2026-08-26'}]}

def release(rid=R,lengths=(121000,137000),label=True):
 return {'id':rid,'title':ALBUM['title'],'artist-credit':CREDIT,'release-group':{'id':G},'status':'Official','date':'2026-08-26','label-info':[{'label':{'name':'Sub Pop Records'}}] if label else [],'media':[{'position':1,'track-count':len(lengths),'tracks':[{'number':str(i+1),'title':'Track '+str(i+1),'length':l} for i,l in enumerate(lengths)]}]}
class Fake:
 def __init__(self):self.calls=[];self.group=GROUP;self.releases=[release()];self.stats={};self.errors={}
 def mb(self,k,id=None,**params):
  self.calls.append((k,id,params))
  if k=='release-group' and id==G:return self.group
  if k=='release-group' and not id:return {'release-groups':[self.group]}
  if k=='release' and not id:return {'releases':self.releases}
  if k=='release':return next((r for r in self.releases if r['id']==id),{})
  if k=='artist' and id==A:return {**ART,'relations':[{'type':'social network','url':{'resource':'https://www.instagram.com/full_life_consequences/'}},{'type':'official homepage','url':{'resource':'http://youthagainstsatan.com/'}},{'type':'wikidata','url':{'resource':'https://www.wikidata.org/wiki/Q123'}}]}
  return {}
 def get(self,url,payload=None):
  self.calls.append((url,payload))
  host=urlparse(url).hostname
  if host=='www.wikidata.org':return {'entities':{'Q123':{'claims':{'P434':[{'mainsnak':{'datavalue':{'value':A}}}]},'sitelinks':{'enwiki':{'title':'Lex Walton'}}}}}
  if host=='en.wikipedia.org':return {'query':{'pages':[{'pageprops':{'wikibase_item':'Q123'},'extract':'Biography fixture.','fullurl':'https://en.wikipedia.org/wiki/Lex_Walton'}]}}
  if 'metadata/release_group' in url:return {G:{'tag':{'release_group':[{'genre_mbid':A,'tag':'noise pop','count':3},{'tag':'untyped tag','count':8}]}}}
  if 'popularity/release-group' in url:return [{'release_group_mbid':G,'total_listen_count':30,'total_user_count':5}]
  return {}
class Tests(unittest.TestCase):
 def test_release_duration_and_label(self):
  r,tracks=m.release_fields(release());self.assertEqual(r,{'track_count':'2','duration':'4:18','label':'Sub Pop Records'});self.assertEqual(len(tracks),2)
 def test_unknown_length_no_false_total(self):
  r,t=m.release_fields(release(lengths=(123000,None)));self.assertNotIn('duration',r);self.assertEqual(r['track_count'],'2')
 def test_incomplete_listing_no_false_total(self):
  r=release();r['media'][0]['track-count']=7;f,t=m.release_fields(r);self.assertEqual(f['track_count'],'7');self.assertNotIn('duration',f);self.assertEqual(t,[])
 def test_full_enrichment(self):
  c=Fake();v=m.enrich(c,ALBUM,{},{});self.assertEqual(v['group'],G);self.assertEqual(v['fields']['duration'],'4:18');self.assertEqual(v['sources']['label'],m.mb_url('release',R));p=v['profiles'][0];self.assertEqual(p['instagram'],'https://www.instagram.com/full_life_consequences/');self.assertEqual(p['website'],'https://youthagainstsatan.com/');self.assertEqual(p['bio'],'Biography fixture.');self.assertEqual(v['listenbrainz']['tags'],['noise pop']);self.assertEqual(v['listenbrainz']['listeners'],5)
 def test_select_complete_alternative(self):
  c=Fake();c.releases=[release(lengths=(None,1000),label=False),release(R2)];v=m.enrich(c,ALBUM,{},{});self.assertEqual(v['release_source'],m.mb_url('release',R2));self.assertEqual(v['fields']['duration'],'4:18')
 def test_ambiguous_group_rejected(self):
  class Ambiguous(Fake):
   def mb(self,k,id=None,**params):
    if k=='release-group' and not id:return {'release-groups':[GROUP,{**GROUP,'id':R2}]}
    return super().mb(k,id,**params)
  v=m.enrich(Ambiguous(),ALBUM,{},{});self.assertFalse(v['fields']);self.assertFalse(v['profiles'])
 def test_wrong_artist_rejected(self):
  c=Fake();c.group={**GROUP,'artist-credit':[{'name':'Other'}]};v=m.enrich(c,{**ALBUM,'mbid':G},{},{});self.assertFalse(v['fields'])
 def test_social_historical_and_post_filtered(self):
  p=m.url_relations({},[{'type':'social network','ended':True,'url':{'resource':'https://www.instagram.com/old/'}},{'type':'social network','url':{'resource':'https://www.instagram.com/p/123'}},{'type':'social network','url':{'resource':'https://www.instagram.com/current/'}}]);self.assertEqual(p['instagram'],'https://www.instagram.com/current/')
 def test_wiki_disambiguation_rejected(self):
  class Wrong(Fake):
   def get(self,url,payload=None):
    if urlparse(url).hostname=='en.wikipedia.org':return {'query':{'pages':[{'pageprops':{'wikibase_item':'Q999'},'extract':'Wrong person.'}]}}
    return super().get(url,payload)
  v=m.enrich(Wrong(),ALBUM,{},{});self.assertNotIn('bio',v['profiles'][0])
 def test_curated_lex_offline(self):
  seed=m.seed_for(ALBUM,m.load(m.BASE/'scripts/core_verified.json',[]));v=m.enrich(m.OfflineClient(),ALBUM,seed,{});self.assertEqual(v['fields']['duration'],'20:00');self.assertEqual(v['fields']['track_count'],'7');self.assertEqual(len(v['tracks']),7);self.assertEqual(v['fields']['producers'],'Lex Walton, Dan Boeckner');self.assertIn('instagram',v['profiles'][0]);self.assertIn('bio',v['profiles'][0]);self.assertEqual(v['group'],G)
 def test_today_priority_and_catalog_unchanged(self):
  with tempfile.TemporaryDirectory() as d:
   site=Path(d)/'site';(site/'data').mkdir(parents=True);catalog=[{**ALBUM,'id':'zzz'}, {**ALBUM,'id':'aaa','title':'Different'}];agenda={'2026-12-15':{'id':'zzz'},'2026-12-16':{'id':'aaa'}};p=site/'data/catalog.json';p.write_text(json.dumps(catalog));(site/'data/agenda.json').write_text(json.dumps(agenda));original=p.read_bytes();c=Fake();v=m.build(site,Path(d)/'cache.json',1,c,now=int(dt.datetime(2026,12,15,12,tzinfo=dt.timezone.utc).timestamp()),seeds=[]);self.assertIn('zzz',v);self.assertNotIn('aaa',v);self.assertEqual(original,p.read_bytes());self.assertTrue((site/'core-metadata/index.json').is_file())
 def test_formats_and_cd_reference_are_separate_from_digital_resolution(self):
  c=Fake();r=release();r['media'][0]['format']='CD';c.releases=[r];v=m.enrich(c,ALBUM,{},{});self.assertEqual(v['fields']['release_formats'],'CD');self.assertEqual(v['cd_source'],m.mb_url('release',R));self.assertNotIn('digital_audio',v)
 def test_lex_resolution_and_spotify_seed_offline(self):
  seed=m.seed_for(ALBUM,m.load(m.BASE/'scripts/core_verified.json',[]));v=m.enrich(m.OfflineClient(),ALBUM,seed,{});self.assertEqual(v['digital_audio']['bits'],24);self.assertEqual(v['digital_audio']['khz'],96);self.assertEqual(v['links']['spotify'],'https://open.spotify.com/album/1HAX0TGlTlX3OPC3itekn7')
 def test_qobuz_opt_in_and_exact_identity(self):
  item={'title':ALBUM['title'],'artist':{'name':ALBUM['artist']},'release_date_original':'2026-08-26','tracks_count':7,'maximum_bit_depth':24,'maximum_sampling_rate':96,'url':'https://www.qobuz.com/se-en/album/ultimate-love-forever-lex-walton/w2cibau6yccdc'}
  class Q:
   def __init__(self):self.items=[item]
   def get(self,url):return {'albums':{'items':self.items}}
  c=Q()
  with patch.dict('os.environ',{'QOBUZ_APP_ID':'test-id','QOBUZ_METADATA_AUTHORIZED':'false'}):self.assertIsNone(m.qobuz_resolution(c,ALBUM,{'track_count':'7'}))
  with patch.dict('os.environ',{'QOBUZ_APP_ID':'test-id','QOBUZ_METADATA_AUTHORIZED':'true'}):
   self.assertEqual(m.qobuz_resolution(c,ALBUM,{'track_count':'7'})['khz'],96);self.assertIsNone(m.qobuz_resolution(c,ALBUM,{'track_count':'8'}));c.items=[item,item];self.assertIsNone(m.qobuz_resolution(c,ALBUM,{'track_count':'7'}))
 def test_streaming_links_validate_provider_and_path(self):
  result={};m.streaming_links(result,[{'url':{'resource':'https://open.spotify.com/album/1HAX0TGlTlX3OPC3itekn7'}},{'url':{'resource':'https://tidal.com/browse/album/123456'}},{'url':{'resource':'https://evil.example/album/123456'}}]);self.assertEqual(len(result['links']),2);self.assertIn('tidal',result['links'])
if __name__=='__main__':unittest.main()
