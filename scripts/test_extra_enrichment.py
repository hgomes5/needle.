import json, tempfile, unittest
from pathlib import Path
from extra_enrichment import build, discogs_fields, discogs_match, manual_index, fanart, audiodb, lastfm, TTL

GID='57abbb77-2308-4813-8367-e17f34d99238';AID='12345678-1234-1234-1234-123456789abc'
A={'id':GID,'mbid':GID,'artist':'Band','title':'Record','date':'2024-01-01','label':'Verified label','artist_profiles':[{'name':'Band','source':'https://musicbrainz.org/artist/'+AID}]}
D={'id':1,'title':'Record','year':2024,'artists':[{'name':'Band (2)'}],'extraartists':[{'name':'Producer','role':'Producer','tracks':''},{'name':'Wrong','role':'Producer','tracks':'1'},{'name':'Engineer','role':'Mastered By'}],'labels':[{'name':'Other'}],'companies':[{'name':'Studio','entity_type_name':'Recorded At'}]}
class Fake:
 def __init__(self):self.stats={};self.calls=[]
 def get(self,p,u,h=None):
  self.calls.append((p,u));self.stats[p]=self.stats.get(p,0)+1
  if p=='discogs':return {'results':[{'id':1}]} if 'search?' in u else D
  if p=='fanart':return {'mbid':AID,'name':'Band','artistthumb':[{'url':'https://assets.fanart.tv/a.jpg','likes':'2'},{'url':'https://assets.fanart.tv/b.jpg','likes':'10'}]}
  if p=='theaudiodb':return {'artists':[{'strMusicBrainzID':AID,'strArtist':'Band','idArtist':'1','strCountry':'Portugal','intFormedYear':'2020','strBiographyPT':'Bio autorizada','strCreativeCommons':'No','strArtistThumb':'https://www.theaudiodb.com/a.jpg'}]}
  if p=='lastfm':return {'album':{'name':'Record','artist':'Band','mbid':GID,'url':'https://www.last.fm/music/Band/Record','tags':{'tag':[{'name':'indie'}]}}}
  return {}
class Tests(unittest.TestCase):
 def test_exact_credit_and_year(self):
  self.assertTrue(discogs_match(D,A));self.assertFalse(discogs_match(dict(D,year=2025),A));self.assertFalse(discogs_match(dict(D,title='Another'),A));self.assertEqual(discogs_fields(D)['producers'],'Producer');self.assertEqual(discogs_fields(D)['studio'],'Studio')
 def test_fanart(self):self.assertTrue(fanart(Fake(),A['artist_profiles'][0],'key')['photo']['url'].endswith('/b.jpg'))
 def test_audiodb_identity(self):
  v=audiodb(Fake(),A['artist_profiles'][0],'key');self.assertEqual(v['fields']['area'],'Portugal');self.assertNotIn('photo',v);self.assertIsNone(audiodb(Fake(),dict(A['artist_profiles'][0],name='Other'),'key'))
 def test_lastfm_identity(self):self.assertEqual(lastfm(Fake(),A,'key')['tags'],['indie']);self.assertIsNone(lastfm(Fake(),dict(A,title='Other'),'key'))
 def test_manual(self):
  row={'id':GID,'artist':'Band','title':'Record','provider':'qobuz','source':'https://www.qobuz.com/album/record/123','permission':'verified authorized reference','edition':'2024 edition','bits':24,'khz':96}
  self.assertEqual(manual_index([A],[row])[GID][0]['audio'],{'bits':24,'khz':96});self.assertEqual(manual_index([A],[dict(row,title='wrong')]),{});self.assertNotIn('audio',manual_index([A],[dict(row,edition='')])[GID][0])
 def test_build_permissions_expiry_and_no_catalog_mutation(self):
  with tempfile.TemporaryDirectory() as d:
   site=Path(d)/'site';(site/'data').mkdir(parents=True);catalog=site/'data/catalog.json';catalog.write_text(json.dumps([A]));before=catalog.read_bytes();(site/'data/agenda.json').write_text('{}');cache=Path(d)/'cache.json';env={'DISCOGS_TOKEN':'x','FANART_API_KEY':'x','THEAUDIODB_API_KEY':'x','LASTFM_API_KEY':'x'}
   f=Fake();self.assertEqual(build(site,cache,10,f,env,100000)['albums'],{});self.assertFalse(f.calls)
   env['EXTRA_ENRICHMENT_PERMITTED_SOURCES']='discogs,fanart,theaudiodb,lastfm';v=build(site,cache,10,Fake(),env,100000);self.assertNotIn('label',v['albums'][GID]['discogs']['fields']);self.assertEqual(v['albums'][GID]['discogs']['expires_at'],100000+TTL['discogs']);self.assertNotIn('discogs',json.loads(cache.read_text())['albums'][GID]);self.assertEqual(catalog.read_bytes(),before)
   v=build(site,cache,0,Fake(),env,100000+TTL['lastfm']+1);self.assertNotIn('lastfm',v['albums'][GID]);self.assertIn('fanart',v['artists'][AID]);v=build(site,cache,0,Fake(),{},100001);self.assertNotIn('fanart',v['artists'][AID]);self.assertEqual(catalog.read_bytes(),before)
if __name__=='__main__':unittest.main()
