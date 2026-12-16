import copy,sys,unittest
from pathlib import Path
from shapely.geometry import box
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from reserve_rail import gross_land_lower_bound,rail_rows,rail_configuration_study
from terminal_siting import review_siting,review_study

def poly(x,y,w,h):return list(box(x,y,x+w,y+h).exterior.coords)
def fixture(n=1):
    # Synthetic geometry-only fixture. Wagon pitch and end allowances are test inputs, not project assumptions.
    def f(tag,cat,x,y,w,h,**kw):return dict(id=tag,category=cat,polygon=poly(x,y,w,h),**kw)
    fs=[f('LAND','boundary',0,0,1000,500),f('AD','admin',30,455,25,15),f('FS','fire_station',75,455,25,15),f('FW','fw_tank',115,455,15,15),f('FWPH','fw_pump',140,455,20,15),f('RW','utility',175,455,20,15,utility_role='raw_water_tank'),f('CR','control',30,400,25,15),f('T1','tank',100,200,10,10,dyke='D1')]
    spurs=[]
    for i in range(n):
        tag='R'+str(i+1);y=335-i*25;length=50//n*14+20
        fs.append(f(tag,'rail_stabling',30,y-2,length,4));spurs.append(dict(facility_id=tag,alignment_m=[[30,y],[30+length,y]],loading_segment_m=[[30,y],[30+length,y]],assigned_wagons=50//n,end_clearances_m=[10,10]))
    return dict(id='test',facilities=fs,dykes=[dict(id='D1',polygon=poly(90,180,50,60))],gates=[dict(role='ENTRY',opening_m=[[25,500],[35,500]]),dict(role='EXIT',opening_m=[[170,500],[180,500]])],terminal_siting=dict(frontage_segment_m=[[0,500],[1000,500]],frontage_depth_m=60,max_gate_distance_m=200,control_behind_admin_required=True),future_reserve_polygon=poly(0,0,1000,150),road_footprint={'type':'Polygon','coordinates':[poly(0,160,1000,8)]},rail_plan=dict(required_wagons=50,wagon_pitch_m=14,loading_spurs=spurs))
def rows(m):return {r['id']:r for r in review_siting(m)}
class ReserveRailTests(unittest.TestCase):
 def test_lower_bound(self):self.assertEqual(gross_land_lower_bound(35),35);self.assertAlmostEqual(gross_land_lower_bound(35,30),50)
 def test_calculated_residual(self):self.assertEqual(rows(fixture())['FUTURE-AREA']['reserve_pct'],32)
 def test_below_thirty_allowed(self):
    m=fixture();m['road_footprint']['coordinates']=[poly(0,100,1000,8)];m['future_reserve_polygon']=None;self.assertEqual(rows(m)['FUTURE-AREA']['reserve_pct'],20);self.assertEqual(rows(m)['FUTURE-AREA']['status'],'MEETS_NUMERIC')
 def test_reserve_wrong_side(self):
    m=fixture();m['future_reserve_polygon']=poly(0,200,1000,150);self.assertEqual(rows(m)['FUTURE-DECLARED']['status'],'FAIL')
 def test_road_overlap(self):
    m=fixture();m['road_footprint']['coordinates']=[poly(0,100,1000,8)];self.assertEqual(rows(m)['FUTURE-DECLARED']['status'],'FAIL')
 def test_missing_reserve(self):
    m=fixture();m.pop('future_reserve_polygon');self.assertEqual(rows(m)['FUTURE-DECLARED']['status'],'HOLD')
 def test_rotation(self):
    m=fixture();p=lambda v:[-v[1],v[0]]
    for f in m['facilities']+m['dykes']:f['polygon']=[p(v) for v in f['polygon']]
    for g in m['gates']:g['opening_m']=[p(v) for v in g['opening_m']]
    m['terminal_siting']['frontage_segment_m']=[p(v) for v in m['terminal_siting']['frontage_segment_m']];m['future_reserve_polygon']=[p(v) for v in m['future_reserve_polygon']];m['road_footprint']['coordinates']=[[p(v) for v in ring] for ring in m['road_footprint']['coordinates']]
    for s in m['rail_plan']['loading_spurs']:
      for k in ('alignment_m','loading_segment_m'):s[k]=[p(v) for v in s[k]]
    self.assertEqual(rows(m)['FUTURE-REAR']['status'],'MEETS_NUMERIC');self.assertEqual(rows(m)['RAIL-50-ALLOCATION']['status'],'MEETS_NUMERIC')
 def test_single(self):self.assertEqual(rows(fixture(1))['RAIL-50-R1']['capacity_wagons'],50)
 def test_double(self):self.assertEqual(rows(fixture(2))['RAIL-50-ALLOCATION']['assigned_wagons'],50)
 def test_short_track(self):
    m=fixture();m['rail_plan']['loading_spurs'][0]['loading_segment_m'][1][0]-=14;self.assertEqual(rows(m)['RAIL-50-R1']['status'],'FAIL')
 def test_missing_pitch(self):
    m=fixture();m['rail_plan'].pop('wagon_pitch_m');self.assertEqual(rows(m)['RAIL-50-BASIS']['status'],'HOLD')
 def test_disconnected_interval(self):
    m=fixture();m['rail_plan']['loading_spurs'][0]['loading_segment_m'][1][1]+=5;self.assertEqual(rows(m)['RAIL-50-R1']['status'],'FAIL')
 def test_duplicate_track(self):
    m=fixture(2);m['rail_plan']['loading_spurs'][1]['facility_id']='R1';self.assertEqual(rows(m)['RAIL-50-REGISTER']['status'],'FAIL')
 def test_no_variety(self):self.assertEqual(rail_configuration_study([fixture(2) for _ in range(3)])['status'],'FAIL')
 def test_variety(self):
    ms=[fixture(n) for n in [1,2,1]]
    for i,m in enumerate(ms):m['id']='ABC'[i]
    r=review_study(ms);self.assertEqual(r['rail_study']['status'],'MEETS_NUMERIC');self.assertEqual(r['rail_study']['single_spur_options'],['A','C']);self.assertEqual(r['rail_study']['two_spur_options'],['B']);self.assertEqual(r['status'],'HOLD')
 def test_explicit_rail_capacity(self):
    m=fixture();m['rail_plan']['required_wagons']=40;m['rail_plan']['loading_spurs'][0]['assigned_wagons']=40;self.assertEqual(rows(m)['RAIL-50-ALLOCATION']['status'],'MEETS_NUMERIC')
 def test_no_rail_when_excluded(self):
    m=fixture();m['rail_required']=False;m.pop('rail_plan');m['facilities']=[f for f in m['facilities'] if f['category']!='rail_stabling'];self.assertFalse(any(k.startswith('RAIL-') for k in rows(m)))
 def test_missing_wagon_count(self):
    m=fixture();m['rail_plan'].pop('required_wagons');self.assertEqual(rows(m)['RAIL-50-BASIS']['status'],'HOLD')
 def test_common_basis(self):
    ms=[fixture(1),fixture(2),fixture(1)];ms[1]['rail_plan']['wagon_pitch_m']=13;self.assertEqual(rail_configuration_study(ms)['status'],'FAIL')
if __name__=='__main__':unittest.main()
