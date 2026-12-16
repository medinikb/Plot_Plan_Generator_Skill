import copy,sys,unittest
from pathlib import Path
from shapely.geometry import box
from shapely.affinity import rotate
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from terminal_siting import review_siting,review_study
from compact_terminal_demo import build
from optimize_terminal_demo import optimize

def poly(x,y,w,h):return list(box(x,y,x+w,y+h).exterior.coords)
def fixture():
    # Synthetic zoning-only fixture, not an engineered terminal.
    def f(tag,cat,x,y,w,h,**kw):return dict(id=tag,category=cat,polygon=poly(x,y,w,h),**kw)
    return dict(id='test',facilities=[f('LAND','boundary',0,0,200,200),f('AD','admin',20,165,20,15),f('FS','fire_station',60,165,20,15),f('FW','fw_tank',90,165,10,15),f('FWPH','fw_pump',110,165,10,15),f('RW','utility',140,165,15,15,utility_role='raw_water_tank'),f('CR','control',20,125,20,15),f('RAIL','rail_stabling',20,80,150,10),f('T1','tank',30,20,10,10,dyke='D1'),f('T2','tank',110,20,10,10,dyke='D2')],dykes=[dict(id='D1',polygon=poly(20,10,30,35)),dict(id='D2',polygon=poly(100,10,30,35))],gates=[dict(role='ENTRY',opening_m=[[15,200],[25,200]]),dict(role='EXIT',opening_m=[[150,200],[160,200]])],terminal_siting=dict(frontage_segment_m=[[0,200],[200,200]],frontage_depth_m=60,max_gate_distance_m=200,control_behind_admin_required=True))
def rear(m):return {r['id']:r for r in review_siting(m) if r['id'].startswith('REAR-TANKAGE')}
class RearTankageTests(unittest.TestCase):
 def test_valid_rear(self):self.assertEqual([r['status'] for r in rear(fixture()).values()],['MEETS_NUMERIC']*2)
 def test_rail_behind_fails(self):
    m=fixture();next(f for f in m['facilities'] if f['id']=='RAIL')['polygon']=poly(20,1,150,5);r=rear(m);self.assertEqual(r['REAR-TANKAGE-D1']['status'],'FAIL');self.assertEqual(r['REAR-TANKAGE-D1']['governing_facility'],'RAIL')
 def test_full_footprint_not_center(self):
    m=fixture();m['dykes'][0]['polygon']=poly(20,10,30,100);self.assertEqual(rear(m)['REAR-TANKAGE-D1']['status'],'FAIL')
 def test_rotated_gate_orientation(self):
    m=fixture()
    def p(v):return [-v[1],v[0]]
    for f in m['facilities']+m['dykes']:f['polygon']=[p(v) for v in f['polygon']]
    for g in m['gates']:g['opening_m']=[p(v) for v in g['opening_m']]
    m['terminal_siting']['frontage_segment_m']=[p(v) for v in m['terminal_siting']['frontage_segment_m']]
    self.assertEqual([r['status'] for r in rear(m).values()],['MEETS_NUMERIC']*2)
 def test_missing_dyke_hold(self):
    m=fixture();m['dykes'].pop();self.assertEqual(rear(m)['REAR-TANKAGE-BASIS']['status'],'HOLD')
 def test_bad_frontage_hold(self):
    m=fixture();m.pop('terminal_siting');self.assertEqual(rear(m)['REAR-TANKAGE-BASIS']['status'],'HOLD')
 def test_legacy_rejected(self):
    for o in 'ABC':self.assertTrue(all(r['status']=='FAIL' for r in rear(build(o,geometry_only=True)[0]).values()))
 def test_legacy_optimizer_blocked(self):
    with self.assertRaisesRegex(ValueError,'rear-tankage gate'):optimize('A')
 def test_study_requires_every_option(self):
    ms=[fixture() for _ in range(3)]
    for o,m in zip('ABC',ms):m['id']=o
    self.assertEqual(review_study(ms)['rear_tankage_options'],list('ABC'))
    next(f for f in ms[2]['facilities'] if f['id']=='RAIL')['polygon']=poly(20,1,150,5)
    self.assertEqual(review_study(ms)['status'],'FAIL')
if __name__=='__main__':unittest.main()
