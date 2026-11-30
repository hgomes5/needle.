import unittest, json, datetime as dt
from nextgen import portrait,listening_note
from classics import expand,SOURCES
from update import key,norm
from unittest.mock import patch
class NextGen(unittest.TestCase):
 def test_photo_license(self):
  entity={'claims':{'P18':[{'mainsnak':{'datavalue':{'value':'Photo.jpg'}}}]}}
  def response(license):
   return lambda url:json.dumps({'query':{'pages':[{'imageinfo':[{'mime':'image/jpeg','thumburl':'https://upload.wikimedia.org/x.jpg','descriptionurl':'https://commons.wikimedia.org/wiki/File:X.jpg','extmetadata':{k:{'value':v} for k,v in {'LicenseShortName':license,'Artist':'<b>Author</b>','LicenseUrl':'https://creativecommons.org/licenses/by/4.0/'}.items()}}]}]}}).encode()
  self.assertEqual(portrait(entity,response('CC BY 4.0'))['author'],'Author');self.assertIsNone(portrait(entity,response('All rights reserved')))
 def test_editorial_preservation(self):
  a={'title':'Album','artist':'Artist','comment':'Manual'};listening_note(a);self.assertEqual(a['comment'],'Manual');a.update(comment_auto=True,sample_tracks=['First','Last'],genre='Jazz',source='Critical list');listening_note(a);self.assertIn('First',a['comment']);self.assertIn('Last',a['comment']);self.assertIn('Critical list',a['comment']);self.assertIn('automático',a['comment_mode'])
 def test_classic_filters_dedup_and_resume(self):
  store={};calls=[];catalog=[]
  def mb(path,params):
   if path.startswith('series/'):return {'relations':[{'release-group':{'id':i}} for i in ['good','comp','same']]}
   gid=path.split('/')[-1];calls.append(gid);return {'id':gid,'title':'Good','primary-type':'Album','secondary-types':['Compilation'] if gid=='comp' else [],'first-release-date':'2001','artist-credit':[{'name':'Artist'}]}
  read=lambda n,d:store.get(n,d);write=lambda n,v:store.__setitem__(n,v)
  expand(catalog,dt.date(2026,11,30),mb,read,write,key,norm);self.assertEqual(len(catalog),1);self.assertEqual(len(calls),3);expand(catalog,dt.date(2026,11,30),mb,read,write,key,norm);self.assertEqual(len(calls),3)
if __name__=='__main__':unittest.main()
