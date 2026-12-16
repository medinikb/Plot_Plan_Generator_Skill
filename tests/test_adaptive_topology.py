import sys,json,unittest,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from adaptive_topology import cell_edges,road_graph,side_clearance_report
from demo_v40 import build
from terminal_siting import review_study
from shapely.geometry import box,mapping
class TestAdaptiveTopology(unittest.TestCase):
    def test_merge_straight_and_shared_edges(self):
        n,l=road_graph(cell_edges(0,0,66,67)+cell_edges(66,0,132,67))
        self.assertEqual(len(n),6);self.assertEqual(len(l),7)
    def test_side_audit_not_nearest_only(self):
        m={'facilities':[{'id':'L','category':'boundary','polygon':list(box(0,0,150,150).exterior.coords)}],'dykes':[{'id':'D','polygon':list(box(23,23,51,51).exterior.coords)}],'road_footprint':mapping(box(0,0,100,100).difference(box(8,8,92,92)))}
        rows={r['side']:r for r in side_clearance_report(m)};self.assertEqual(rows['WEST']['actual_m'],15);self.assertEqual(rows['EAST']['actual_m'],41);self.assertEqual(rows['EAST']['status'],'REVIEW_EXCESS')
    def test_no_facing_road_not_passed_for_dyke(self):
        m={'facilities':[{'id':'L','category':'boundary','polygon':list(box(0,0,100,100).exterior.coords)}],'dykes':[{'id':'D','polygon':list(box(23,23,51,51).exterior.coords)}],'road_footprint':mapping(box(0,0,8,100))}
        rows={r['side']:r for r in side_clearance_report(m)};self.assertIsNone(rows['EAST']['actual_m']);self.assertEqual(rows['EAST']['status'],'HOLD')
    def test_three_legacy_candidates_rejected_by_shared_corridor_gate(self):
        # V4.6 deliberately tightens owner acceptance. Historical geometry must
        # still meet inherited numerical checks but not pass the new gate.
        from shapely.geometry import shape,Polygon
        p=json.loads((ROOT/'examples/terminal_v40_parameters.json').read_text());models=[]
        with tempfile.TemporaryDirectory() as t:
            for a,old in zip('ABC',[502440,325850,318720]):
                out=Path(t)/a
                with self.assertRaises(AssertionError):build(a,out,False,p[a])
                model=json.loads((out/'engineering_model.json').read_text());r=json.loads((out/'oisd_review.json').read_text())
                land=next(Polygon(f['polygon']) for f in model['facilities'] if f['category']=='boundary').area
                self.assertLess(land,old);self.assertAlmostEqual(model['future_land_report']['future_pct'],100*model['future_land_report']['future_m2']/land);self.assertIsNone(model['future_land_report']['explicit_minimum_percent'])
                self.assertAlmostEqual(min(x['actual_m'] for x in json.loads((out/'road_setback_review.json').read_text())),15)
                self.assertFalse(r['eligible_for_optimization']);self.assertFalse(r['pair_counts'].get('FAIL',0) or r['pair_counts'].get('CONDITIONAL_FAIL',0))
                self.assertEqual([x['id'] for x in r['gates'] if x['status'] in ('FAIL','CONDITIONAL_FAIL')],['ROAD-SHARED-CORRIDOR'])
                self.assertGreater(model['road_topology']['junction_counts']['T'],model['road_topology']['junction_counts']['X'])
                s=json.loads((out/'side_clearance_review.json').read_text());self.assertTrue(all(15<=x['actual_m']<=15.5 for x in s if x['id'] in ['DYKE-ETH','DYKE-BD']));models.append(model)
        self.assertEqual(review_study(models)['status'],'HOLD')
if __name__=='__main__':unittest.main()
