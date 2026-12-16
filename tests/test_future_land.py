import sys,unittest,copy
from pathlib import Path
from shapely.geometry import box,mapping,shape
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from future_land import calculate,apply

def fixture():
    return dict(facilities=[dict(id='L',category='boundary',polygon=list(box(0,0,100,100).exterior.coords)),dict(id='F',category='utility',polygon=list(box(10,20,30,40).exterior.coords))],dykes=[],road_footprint=mapping(box(0,45,100,50)),terminal_siting=dict(frontage_segment_m=[[0,0],[100,0]]))
class FutureLandTests(unittest.TestCase):
    def test_actual_area(self):
        m=fixture();r=apply(m);self.assertEqual(r['future_pct'],50);self.assertEqual(r['future_m2']+r['non_future_m2'],10000);self.assertEqual(shape(m['future_reserve_polygon']).area,5000)
    def test_less_than_30(self):
        m=fixture();m['road_footprint']=mapping(box(0,80,100,85));r=calculate(m);self.assertEqual(r['future_pct'],15);self.assertNotEqual(r['status'],'FAIL')
    def test_zero(self):
        m=fixture();m['road_footprint']=mapping(box(0,95,100,100));r=apply(m);self.assertEqual(r['future_pct'],0);self.assertIsNone(m['future_reserve_polygon'])
    def test_all_facilities_not_only_dykes(self):
        m=fixture();m['facilities'].append(dict(id='REAR',category='warehouse',polygon=list(box(40,60,60,80).exterior.coords)));self.assertEqual(calculate(m)['future_pct'],20)
    def test_exclusions(self):
        m=fixture();m['land_exclusion_polygons']=[mapping(box(40,50,60,100))];r=calculate(m);self.assertEqual(r['future_pct'],40);self.assertEqual(len(r['parts']),2);self.assertEqual(r['largest_contiguous_m2'],2000)
    def test_user_minimum_only_if_explicit(self):
        m=fixture();m['future_minimum_percent']=60;self.assertEqual(calculate(m)['status'],'FAIL');m['future_minimum_percent']=10;self.assertEqual(calculate(m)['status'],'GEOMETRIC_HOLD')
    def test_missing_road(self):
        m=fixture();del m['road_footprint'];self.assertRaises(ValueError,calculate,m)
    def test_berm(self):
        m=fixture();m['road_berm_footprint']=mapping(box(0,44,100,52));self.assertEqual(calculate(m)['future_pct'],48)
    def test_outside(self):
        m=fixture();m['facilities'][1]['polygon']=list(box(90,90,110,110).exterior.coords);self.assertRaises(ValueError,calculate,m)
    def test_unknown_boundary(self):
        m=fixture();m['facilities'].pop(0);self.assertRaises(ValueError,calculate,m)
    def test_extra_operating_envelope(self):
        m=fixture();m['current_operating_envelope_polygons']=[mapping(box(10,60,90,75))];self.assertEqual(calculate(m)['future_pct'],25)
if __name__=='__main__':unittest.main()
