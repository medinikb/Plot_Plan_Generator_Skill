import unittest, tempfile
from pathlib import Path
import ezdxf
from road_junction import build, emit, new_doc, norm, sub

def spec(kind, angles, widths=None):
    widths=widths or [7000]*len(angles)
    legs=[dict(id=chr(65+i),angle_deg=a,width_mm=w,length_mm=40000) for i,(a,w) in enumerate(zip(angles,widths))]
    order=sorted(legs,key=lambda l:l['angle_deg']%360)
    returns={f"{l['id']}->{order[(i+1)%len(order)]['id']}":8000 for i,l in enumerate(order)}
    return dict(kind=kind,units='mm',node_mm=[100000,200000],legs=legs,return_radii_mm=returns,centerline_radius_mm=12000)

class RoadTests(unittest.TestCase):
    def test_supported_cases(self):
        for kind,angles,widths,arcs in [('T',[0,90,180],[7000,9000,7000],2),('X',[20,110,200,290],[7000,9000,7000,9000],4),('Y',[0,120,240],None,3),('BEND',[15,105],None,2)]:
            with self.subTest(kind=kind):
                model=build(spec(kind,angles,widths)); doc=new_doc(); emit(model,doc)
                with tempfile.TemporaryDirectory() as d:
                    p=Path(d)/'test.dxf'; doc.saveas(p); re=ezdxf.readfile(p)
                    a=re.audit(); self.assertFalse(a.errors or a.fixes)
                    entities=list(re.modelspace().query('ARC[layer=="ROAD_EDGE"]')); self.assertEqual(len(entities),arcs)
                    expected=[e for c in model['edge_chains'] for e in c if e['type']=='ARC']
                    for actual,want in zip(entities,expected):
                        self.assertAlmostEqual(actual.dxf.radius,want['radius'])
                        for p0 in [actual.start_point,actual.end_point]:
                            self.assertLess(min(norm(sub(p0,want[k])) for k in ['start','end']),1e-5)
                    self.assertTrue(all(e.dxf.color==256 and e.dxf.linetype=='BYLAYER' for e in re.modelspace()))
    def test_missing_radius(self):
        s=spec('T',[0,90,180]); s['return_radii_mm']={}
        with self.assertRaisesRegex(ValueError,'HOLD'): build(s)
    def test_short_approach(self):
        s=spec('T',[0,90,180]); s['legs'][1]['length_mm']=5000
        with self.assertRaisesRegex(ValueError,'outside approach'): build(s)
    def test_unequal_through(self):
        with self.assertRaisesRegex(ValueError,'transition'): build(spec('T',[0,90,180],[7000,7000,9000]))
    def test_bend_inner_radius(self):
        s=spec('BEND',[0,90]); s['centerline_radius_mm']=3000
        with self.assertRaisesRegex(ValueError,'half width'): build(s)
    def test_bad_units(self):
        s=spec('T',[0,90,180]); s['units']='m'
        with self.assertRaisesRegex(ValueError,'units'): build(s)
    def test_bad_type(self):
        with self.assertRaisesRegex(ValueError,'perpendicular'): build(spec('T',[0,80,180]))
    def test_rotated_bend_wrap(self):
        self.assertEqual(len(build(spec('BEND',[350,80]))['edge_chains']),2)

if __name__=='__main__': unittest.main(verbosity=2)
