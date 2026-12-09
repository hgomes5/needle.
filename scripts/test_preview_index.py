import unittest
from preview_index import valid,jamendo_match,license_url
A={'id':'example','title':'Example','artist':'Artist','date':'2020-01-01','track_count':2,'sample_tracks':['First']}
P={'album':'Example','artist':'Artist','title':'First','release_year':'2020','disc':1,'track':1,'starts_at':0,'credit':'Artist','provider':'Editora','url':'https://example.test/track.mp3','source':'https://example.test/album','license_url':'https://creativecommons.org/licenses/by/4.0/'}
ROW={'name':'Example','artist_name':'Artist','releasedate':'2020-01-01','tracks':[{'id':'123','name':'Second','position':'2'},{'id':'456','name':'First','position':'1','audio':'https://prod-1.storage.jamendo.com/?trackid=456','license_ccurl':'http://creativecommons.org/licenses/by/4.0/'}]}
class Test(unittest.TestCase):
 def test_valid(self):self.assertTrue(valid(A,P))
 def test_nd(self):self.assertIsNone(valid(A,dict(P,license_url='https://creativecommons.org/licenses/by-nd/4.0/')))
 def test_wrong_track(self):self.assertIsNone(valid(A,dict(P,track=2)))
 def test_wrong_recording(self):self.assertIsNone(valid(A,dict(P,release_year='2021')))
 def test_explicit_permission(self):self.assertTrue(valid(A,dict(P,license_url=None,permission='audiovisual',permission_url='https://example.test/permission')))
 def test_jamendo_order(self):self.assertEqual(jamendo_match(A,[ROW],'2026-12-09')['title'],'First')
 def test_jamendo_no_substitution(self):self.assertIsNone(jamendo_match(A,[dict(ROW,artist_name='Other')],'2026-12-09'))
 def test_jamendo_ambiguous(self):self.assertIsNone(jamendo_match(A,[ROW,ROW],'2026-12-09'))
 def test_jamendo_without_track_title(self):self.assertIsNone(jamendo_match(dict(A,sample_tracks=[]),[ROW],'2026-12-09'))
if __name__=='__main__':unittest.main()
