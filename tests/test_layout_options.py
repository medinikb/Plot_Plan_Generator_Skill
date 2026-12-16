import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from compare_layout_options import evaluate,CHECKS

class OptionsTest(unittest.TestCase):
    def setUp(self): self.d=json.loads((ROOT/'examples/option-study-demo.json').read_text())
    def test_conditional_and_rejections(self):
        r=evaluate(self.d);self.assertEqual(r['status'],'CONDITIONAL_ONLY');self.assertEqual(r['failed_count'],2);self.assertEqual(r['objective_leaders']['A_min_land'],'C1');self.assertEqual(r['objective_leaders']['C_max_optional_reserve'],'C3');self.assertIsNone(r['objective_leaders']['B_lowest_comparable_lifecycle_cost'])
    def test_no_hard_failure_override(self):
        self.d['candidates'][0]['checks']['verified_clearances']={'status':'FAIL','evidence':'test'};r=evaluate(self.d);self.assertNotIn('C1',r['pool_ids'])
    def test_missing_evidence_holds(self):
        self.d['basis_status']='APPROVED';self.d['candidates']=[self.d['candidates'][0]];self.d['candidates'][0]['checks']={k:{'status':'PASS'} for k in CHECKS};self.assertEqual(evaluate(self.d)['rows'][0]['status'],'HOLD')
    def test_fixed_land_objective(self):
        c=self.d['candidates'][0];self.d['candidates']=[c];self.d['land_mode']='fixed';self.d['fixed_land_polygons']=c['land_polygons'];r=evaluate(self.d)['rows'][0];self.assertEqual(r['land_objective_m2'],55*35);self.assertEqual(r['land_m2'],60*45)
    def test_union_area_no_double_count(self):
        c=self.d['candidates'][0];c['land_polygons']*=2;self.d['candidates']=[c];self.assertEqual(evaluate(self.d)['rows'][0]['land_m2'],60*45)
    def test_cost_basis_comparability(self):
        self.d['candidates']=self.d['candidates'][:3]
        for i,c in enumerate(self.d['candidates']):c['lifecycle_cost']={'value':[500,400,600][i],'currency':'INR','basis':'synthetic common basis','approved':True}
        r=evaluate(self.d);self.assertTrue(r['comparable_cost']);self.assertEqual(r['objective_leaders']['B_lowest_comparable_lifecycle_cost'],'C2');self.assertEqual(r['distinct_objective_leader_count'],3)
        self.d['candidates'][1]['lifecycle_cost']['basis']='different';self.assertFalse(evaluate(self.d)['comparable_cost'])
    def test_failed_scope(self):
        r=evaluate(self.d);row=next(x for x in r['rows'] if x['id']=='C5');self.assertEqual(row['status'],'FAIL');self.assertIn('inventory or footprint area differs from frozen basis',row['failures'])
    def test_boundary_only_variation_rejected(self):
        r=evaluate(self.d);row=next(x for x in r['rows'] if x['id']=='C4');self.assertEqual(row['duplicate_of'],'C1');self.assertEqual(row['status'],'FAIL')
if __name__=='__main__':unittest.main()
