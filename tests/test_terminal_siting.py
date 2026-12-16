import unittest,sys,copy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from terminal_siting import review_siting,review_study
from compact_terminal_demo import build
class TerminalSitingTests(unittest.TestCase):
 def setUp(self):self.m=build('A',geometry_only=True)[0]
 def rows(self,m):return {r['id']:r for r in review_siting(m)}
 def test_missing_policy(self):self.m.pop('terminal_siting');self.assertEqual(self.rows(self.m)['FRONTAGE-BASIS']['status'],'HOLD')
 def test_missing_water(self):self.m['facilities']=[f for f in self.m['facilities'] if f['id']!='RW-01'];self.assertEqual(self.rows(self.m)['FRONTAGE-WATER-INVENTORY']['status'],'HOLD')
 def test_frontage_failure(self):self.m['terminal_siting']['frontage_depth_m']=1;self.assertEqual(self.rows(self.m)['FRONTAGE-AD-01']['status'],'FAIL')
 def test_behind(self):self.assertEqual(self.rows(self.m)['CONTROL-BEHIND-ADMIN']['status'],'MEETS_NUMERIC');a=next(f for f in self.m['facilities'] if f['id']=='AD-01');c=next(f for f in self.m['facilities'] if f['id']=='CR-01');c['polygon']=a['polygon'];self.assertEqual(self.rows(self.m)['CONTROL-BEHIND-ADMIN']['status'],'FAIL')
 def test_wrong_gate(self):self.m['gates'][0]['opening_m']=[[0,0],[8,0]];self.assertEqual(self.rows(self.m)['FRONTAGE-BASIS']['status'],'HOLD')
 def test_study_rear_not_optional(self):
  ms=[build(o,geometry_only=True)[0] for o in 'ABC'];self.assertEqual(review_study(ms)['rear_options'],['A']);ms[0]['terminal_siting']['control_behind_admin_required']=False;self.assertEqual(review_study(ms)['status'],'FAIL')
if __name__=='__main__':unittest.main()
