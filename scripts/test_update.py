import unittest,datetime as dt
from update import schedule,eligible,cutoff,read
class DailyTest(unittest.TestCase):
 def test_no_repeat_and_stability(self):
  day=dt.date(2026,11,30);c=read('catalog.json',[]);a=schedule(c,{},day,9)
  self.assertEqual(len(a),10);self.assertEqual(len({x['id'] for x in a.values()}),10)
  self.assertEqual(sum(x['kind']=='recent' for x in a.values()),7)
  self.assertEqual(a,schedule(list(reversed(c)),a.copy(),day,9))
  self.assertEqual(a,schedule(list(reversed(c)),{},day,9))
 def test_cutoff(self):
  day=dt.date(2026,11,30);self.assertEqual(cutoff(day),dt.date(2026,5,30))
  self.assertFalse(eligible({'kind':'recent','date':'2026-05-29'},day,'recent'))
  self.assertFalse(eligible({'kind':'recent','date':'2026-12-01'},day,'recent'))
  self.assertTrue(eligible({'kind':'recent','date':'2026-05-30'},day,'recent'))
 def test_empty_pool_does_not_reroll(self):
  day=dt.date(2026,11,30);self.assertEqual(schedule([],{},day),{})
 def test_catalog(self):
  c=read('catalog.json',[]);a=read('agenda.json',{});ids={x['id'] for x in c}
  self.assertEqual(len(c),len(ids));self.assertTrue(all(x['id'] in ids for x in a.values()));self.assertTrue(all(x.get('cover') for x in c))
if __name__=='__main__':unittest.main()
