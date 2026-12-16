import copy,json,sys,unittest,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from oisd_review import *
def tank(id,cls='A',d=24,dyke='D1',x=0,roof='fixed'):
    return dict(id=id,category='tank',category_confirmed=True,classification_confirmed=True,petroleum_class=cls,circle=[x,0,d],dyke=dyke,roof_group=roof,height_m=12,complete_contents_kl=5000,safe_capacity_kl=4800)
def f(id,cat):return dict(id=id,category=cat,category_confirmed=True,polygon=[[80,0],[90,0],[90,10],[80,10]])
class TestOISD(unittest.TestCase):
    def test_tables_symmetric(self):
        for t in R['tables'].values():
            for i in range(len(t['keys'])):
                for j in range(len(t['keys'])):self.assertEqual(t['cells'][i][j],t['cells'][j][i])
    def test_firewater_both_types(self):
        for cl in 'ABC':
            for ca in ('fw_tank','fw_pump'):self.assertEqual(resolve(tank('a',cl),f('f',ca),{},'large')[0],60)
    def test_control_note(self):
        a=tank('a');b=f('b','control');self.assertEqual(resolve(a,b,{'receipt_mode':'pipeline','control_room_blast_resistant':False},'large')[0],60);self.assertEqual(resolve(a,b,{'receipt_mode':'pipeline','control_room_blast_resistant':True},'large')[0],30);self.assertEqual(resolve(tank('a','B'),b,{'receipt_mode':'rail'},'large')[0],30)
    def test_dyke_spacing(self):
        self.assertEqual(resolve(tank('a'),tank('b',d=26),{},'large')[0],12.5);self.assertEqual(resolve(tank('a'),tank('b',d=26,dyke='D2'),{},'large')[0],30);self.assertEqual(resolve(tank('a',d=60),tank('b',d=55),{},'large')[0],115/3)
    def test_boundary_conditional(self):
        r=resolve(tank('a'),f('b','boundary'),{},'large');self.assertEqual(r[0],20);self.assertTrue(r[3])
    def test_bay_centres(self):
        a=tank('a',d=20);b=f('b','truck');b.update(bay_centres=[[35,0],[45,0]],handled_class='A');self.assertEqual(distance(a,b),25);self.assertEqual(resolve(a,b,{},'large')[0],30);b.pop('bay_centres');self.assertIsNone(resolve(a,b,{},'large')[0])
    def test_gantry_note(self):
        a=f('a','truck');a.update(bay_centres=[[80,0]],handled_class='A');b=copy.deepcopy(a);b['id']='b';self.assertEqual(resolve(a,b,{},'large')[0],15);self.assertEqual(resolve(a,f('b','wagon'),{},'large')[0],50)
    def test_x_and_unknown_hold(self):
        self.assertIsNone(resolve(f('a','substation'),f('b','control'),{'receipt_mode':'pipeline'},'large')[0]);self.assertIsNone(resolve(tank('a',None),f('b','utility'),{},'large')[0])
    def test_small_formula(self):
        self.assertEqual(resolve(tank('a','B',8),f('b','boundary'),{},'small')[0],8);self.assertEqual(resolve(tank('a','A',8),tank('b','C',8),{},'small')[0],4)
    def test_dyke_volume(self):
        ts=[tank('a'),tank('b')];d=dict(geometry_basis='vertical_walls_flat_floor',inside_area_m2=6000,wall_height_m=1.8,liquid_depth_m=1.5,other_displacement_liquid_m3=100,other_displacement_crest_m3=120,inputs_approved=True)
        r=dyke_volume(d,ts);self.assertEqual(r['status'],'MEETS_NUMERIC');self.assertAlmostEqual(r['net_m3'],(6000-math.pi*12**2)*1.5-100);self.assertGreater(r['freeboard_volume_m3'],.1*r['net_m3']);self.assertLess(r['area_lower_bound_m2'],6000);d['inside_area_m2']=2000;self.assertEqual(dyke_volume(d,ts)['status'],'FAIL');d.pop('wall_height_m');self.assertEqual(dyke_volume(d,ts)['status'],'HOLD')
    def test_missing_roof_above50(self):
        self.assertIsNone(resolve(tank('a',d=60,roof=None),tank('b',d=55),{},'large')[0])
    def test_demo_rejected(self):
        d=json.loads((ROOT/'examples/oisd_engineering_demo_B.json').read_text());r=review(d);self.assertEqual(r['pair_count'],325);self.assertEqual(r['status'],'REJECT_OR_REDESIGN');self.assertFalse(r['eligible_for_optimization']);self.assertTrue(any(x['id']=='DYKE-ETH-ROADS' and x['status']=='FAIL' for x in r['gates']));self.assertTrue(any(x['id']=='DYKE-MS-VOLUME' and x['status']=='HOLD' for x in r['gates']))
if __name__=='__main__':unittest.main()
