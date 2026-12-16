import sys,unittest,copy
from pathlib import Path
from shapely.geometry import box,mapping
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from emergency_access import review_emergency_access
from terminal_siting import review_siting

class EmergencyAccessTests(unittest.TestCase):
    def setUp(self):
        self.m={'facilities':[{'id':'L','category':'boundary','polygon':list(box(0,0,100,100).exterior.coords)}], 'gates':[{'id':'G-01','role':'ENTRY','width_m':8,'opening_m':[(16,0),(24,0)]},{'id':'G-02','role':'EXIT','width_m':8,'opening_m':[(76,0),(84,0)]},{'id':'G-03','role':'EMERGENCY_EXIT','width_m':8,'opening_m':[(100,46),(100,54)]}], 'road_width_m':8,'road_footprint':mapping(unary_union([box(16,-10,24,54),box(76,-10,84,54),box(16,46,110,54)]))}
    def result(self,key):return next(r for r in review_emergency_access(self.m) if r['id']=='EG-'+key)
    def test_three_openings(self):
        self.assertEqual(self.result('REGISTER')['status'],'MEETS_NUMERIC');self.assertEqual(self.result('ROAD-CONNECTION')['status'],'MEETS_NUMERIC')
    def test_missing_emergency(self):
        self.m['gates'].pop();self.assertEqual(self.result('REGISTER')['status'],'FAIL')
    def test_duplicate_role(self):
        self.m['gates'][2]['role']='EXIT';self.assertEqual(self.result('REGISTER')['status'],'FAIL')
    def test_unconnected_symbol(self):
        self.m['road_footprint']=mapping(unary_union([box(16,-10,24,54),box(76,-10,84,54),box(16,46,84,54)]));self.assertEqual(self.result('ROAD-CONNECTION')['status'],'FAIL')
    def test_gate_off_boundary(self):
        self.m['gates'][2]['opening_m']=[(95,46),(95,54)];self.assertEqual(self.result('OPENINGS')['status'],'FAIL')
    def test_disconnected_roads(self):
        self.m['road_footprint']=mapping(unary_union([box(16,-10,24,30),box(76,-10,84,54),box(76,46,110,54)]));self.assertEqual(self.result('ROAD-CONNECTION')['status'],'FAIL')
    def test_external_stub_not_approval(self):
        self.assertEqual(self.result('EXTERNAL-APPROACH')['status'],'HOLD');self.assertEqual(self.result('OPERABILITY')['status'],'HOLD')
    def test_no_invented_separation(self):
        self.assertEqual(self.result('SEPARATION')['status'],'HOLD');self.m['emergency_access_basis']={'approved_gate_separation_m':100};self.assertEqual(self.result('SEPARATION')['status'],'FAIL')
    def test_reserve_overlap(self):
        self.m['future_reserve_polygon']=mapping(box(90,40,100,60));self.assertEqual(self.result('ROAD-CONNECTION')['status'],'FAIL')
    def test_width(self):
        self.m['road_width_m']=3;self.assertEqual(self.result('WIDTH')['status'],'FAIL')
    def test_no_exterior_stub(self):
        self.m['road_footprint']=mapping(unary_union([box(16,-10,24,54),box(76,-10,84,54),box(16,46,100,54)]));self.assertEqual(self.result('ROAD-CONNECTION')['status'],'FAIL')
if __name__=='__main__':unittest.main()
