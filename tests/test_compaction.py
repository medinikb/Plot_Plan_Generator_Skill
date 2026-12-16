import sys,unittest,json
from pathlib import Path
from shapely.geometry import box,mapping
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from plot_compaction import *
class TestCompaction(unittest.TestCase):
    def model(self,x=23):
        return {'facilities':[{'id':'L','category':'boundary','polygon':list(box(0,0,100,100).exterior.coords)},{'id':'F','category':'utility','polygon':list(box(x,30,x+10,40).exterior.coords)}],'road_footprint':mapping(box(0,0,8,100))}
    def test_edge_not_center(self):
        r=road_setbacks(self.model())[0];self.assertEqual(r['actual_m'],15);self.assertEqual(r['status'],'MEETS_NUMERIC');self.assertEqual(road_setbacks(self.model(22))[0]['status'],'FAIL')
    def test_missing_road_hold(self):
        m=self.model();m.pop('road_footprint');self.assertEqual(road_setbacks(m)[0]['status'],'HOLD')
    def test_explicit_battery_limit(self):
        m=self.model();m['facilities'][1]['battery_limit_polygon']=list(box(20,25,40,45).exterior.coords);self.assertEqual(road_setbacks(m)[0]['actual_m'],12)
    def test_dyke_not_shell(self):
        m=self.model();m['dykes']=[{'id':'D','polygon':list(box(20,50,60,80).exterior.coords)}];m['facilities'].append({'id':'T','category':'tank','circle':[40,65,10],'dyke':'D'});r={x['id']:x for x in road_setbacks(m)};self.assertNotIn('T',r);self.assertEqual(r['D']['actual_m'],12)
    def test_scale(self):
        self.assertEqual(select_scale(491,452),800);self.assertEqual(select_scale(420,277,margin_m=0),500);self.assertGreaterEqual(select_scale(800,700),1250)
    def test_residual_no_false_reserve(self):
        self.assertEqual(residual_candidates(self.model()),[])
    def test_vacant_cell(self):
        m={'facilities':[{'id':'L','category':'boundary','polygon':list(box(0,0,150,150).exterior.coords)}],'road_footprint':mapping(box(10,10,140,140).difference(box(18,18,132,132)))};r=residual_candidates(m);self.assertEqual(len(r),1);self.assertGreater(r[0]['area_m2'],0);self.assertIn('HOLD',r[0]['status'])
if __name__=='__main__':unittest.main()
