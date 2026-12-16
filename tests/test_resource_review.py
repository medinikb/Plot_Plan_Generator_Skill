import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from resource_review import review_resources, geom, role118, T144
from shapely.geometry import box, mapping

def f(id,c,x,y,w=10,h=10,**k):return dict(id=id,category=c,polygon=[[x,y],[x+w,y],[x+w,y+h],[x,y+h]],**k)
def model(*fs,**k):return dict(facilities=list(fs),basis={'aggregate_storage_kl':1000},**k)
def row(rows,id):return next(r for r in rows if r['id']==id)
class ResourceReview(unittest.TestCase):
    def test_firewater_admin_118(self):
        r=review_resources(model(f('a','admin',0,0),f('b','fw_pump',20,0)));self.assertEqual(row(r,'R118-a-b')['status'],'CONDITIONAL_FAIL')
    def test_shed_firewater(self):
        r=review_resources(model(f('a','lpg_shed',0,0),f('b','fw_tank',60,0)));self.assertEqual(row(r,'R144-a-b')['status'],'CONDITIONAL_FAIL')
    def test_shed_60m_pass_conditional(self):
        r=review_resources(model(f('a','lpg_shed',0,0),f('b','fw_pump',70,0)));self.assertEqual(row(r,'R144-a-b')['status'],'CONDITIONAL_MEETS')
    def test_mound_edge_distinct_from_vessel(self):
        r=review_resources(model(f('m','lpg_mound',0,0),f('b','admin',16,0)));self.assertEqual(row(r,'R144-m-b')['status'],'CONDITIONAL_MEETS');self.assertEqual(row(r,'m-VESSELS')['status'],'HOLD')
    def test_msv_rov_controls(self):
        r=review_resources(model(f('v','lpg_msv',0,0,rov_points=[[25,5]]),f('b','admin',30,0)));self.assertEqual(row(r,'R144-v-b')['status'],'CONDITIONAL_FAIL')
    def test_msv_missing_rov_hold(self):
        r=review_resources(model(f('v','lpg_msv',0,0),f('b','admin',40,0)));self.assertEqual(row(r,'R144-v-b')['status'],'HOLD')
    def test_loading_bay_missing_hold(self):
        r=review_resources(model(f('t','lpg_truck',0,0),f('b','admin',40,0)));self.assertEqual(row(r,'R144-t-b')['status'],'HOLD')
    def test_lpg_rail_centerline_required(self):
        r=review_resources(model(f('t','lpg_wagon',0,0),f('b','admin',60,0)));self.assertEqual(row(r,'R144-t-b')['status'],'HOLD')
    def test_etp_not_api(self):self.assertEqual(role118(f('a','etp',0,0)),20);self.assertEqual(role118(f('b','ows',0,0)),16)
    def test_mound_loop(self):
        r=review_resources(model(f('m','lpg_mound',20,20),road_footprint=mapping(box(0,0,50,50).difference(box(10,10,40,40)))));self.assertEqual(row(r,'m-ROAD-LOOP')['status'],'HOLD')
        r=review_resources(model(f('m','lpg_mound',20,20),road_footprint=mapping(box(0,0,5,50))));self.assertEqual(row(r,'m-ROAD-LOOP')['status'],'FAIL')
    def test_berm_not_pavement(self):
        r=review_resources(model(f('a','admin',20,0),road_footprint=mapping(box(0,0,4,20)),road_berm_footprint=mapping(box(0,0,6,20))));self.assertEqual(row(r,'BERM-a')['status'],'CONDITIONAL_FAIL')
    def test_small_scope(self):
        m=model(f('a','admin',0,0),f('b','fw_pump',20,0));m['basis']['aggregate_storage_kl']=999;r=review_resources(m);self.assertFalse(any(x['id']=='R118-a-b' for x in r))
    def test_no_fabricated_lpg_pump(self):self.assertIsNone(role118(f('x','lpg_pump',0,0)))
if __name__=='__main__':unittest.main()
