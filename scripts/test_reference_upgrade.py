import unittest,copy,json,tempfile,math
from pathlib import Path
import ezdxf
from reference_checks import land,review,road_network
from sheet_template import build
ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'examples/reference_register_demo.json').read_text())
class ReferenceTests(unittest.TestCase):
    def test_land_rectangle(self):
        p,r=land([{'id':str(i),'xy_mm':x} for i,x in enumerate([(0,0),(100000,0),(100000,50000),(0,50000)])]);self.assertAlmostEqual(r['area_m2'],5000);self.assertAlmostEqual(r['perimeter_m'],300);self.assertTrue(all(a['interior_deg']==90 for a in r['angles']))
    def test_reflex_orientation(self):
        nodes=DATA['land_nodes'];_,a=land(nodes);_,b=land(list(reversed(nodes)));self.assertTrue(any(v['interior_deg']>180 for v in a['angles']));self.assertAlmostEqual(a['angle_sum_deg'],(len(nodes)-2)*180);self.assertEqual({v['node']:round(v['interior_deg'],6) for v in a['angles']},{v['node']:round(v['interior_deg'],6) for v in b['angles']})
    def test_invalid_polygon(self):
        with self.assertRaises(ValueError):land([{'id':str(i),'xy_mm':x} for i,x in enumerate([(0,0),(100,100),(0,100),(100,0)])])
    def test_green_union(self):
        x=review(DATA);self.assertEqual(x['green_belt']['area_m2'],1500);self.assertEqual(x['checks']['green_belt'],'PASS');d=copy.deepcopy(DATA);d['green_belts_mm'].append([[-1000,0],[0,0],[0,1000],[-1000,1000]]);self.assertEqual(review(d)['checks']['green_belt'],'FAIL')
    def test_schedule(self):
        x=review(DATA);self.assertEqual(x['tank_schedule']['counts'],{'EXISTING':1,'NEW':1,'FUTURE':1});self.assertEqual(x['tank_schedule']['known_capacity_m3']['FUTURE'],200);d=copy.deepcopy(DATA);d['tanks'][0]['stored_capacity_m3']=None;self.assertEqual(review(d)['checks']['tanks'],'HOLD');d['tanks'][1]['tag']=d['tanks'][0]['tag'];
        with self.assertRaises(ValueError):review(d)
    def test_road_interfaces(self):
        s=DATA['road_network'];self.assertEqual(road_network(s)['status'],'PASS');d=copy.deepcopy(s);p=d['objects'][1]['interfaces'][0];
        for k in ('left_mm','center_mm','right_mm'):p[k][0]+=10
        self.assertEqual(road_network(d)['status'],'FAIL');d=copy.deepcopy(s);d['links']=[];x=road_network(d);self.assertEqual(x['status'],'FAIL');self.assertIn('R2',x['unreachable'])
    def test_invalid_interface(self):
        d=copy.deepcopy(DATA['road_network']);d['objects'][0]['interfaces'][0]['width_mm']=123
        with self.assertRaises(ValueError):road_network(d)
    def test_scaffold(self):
        doc=build();lay=doc.layouts.get('A0_SMT_PROFILE');self.assertEqual(doc.units,4);self.assertAlmostEqual(lay.dxf_layout.dxf.paper_width,1189);self.assertAlmostEqual(lay.dxf_layout.dxf.paper_height,841);self.assertEqual(doc.dimstyles.get('PP_METRES').dxf.dimlfac,.001)
        vp=[v for v in lay.query('VIEWPORT') if v.dxf.layer=='VIEWPORT'][0];self.assertAlmostEqual(vp.dxf.view_height/vp.dxf.height,1500);self.assertTrue(vp.dxf.flags&16384)
        cfg=json.loads((ROOT/'references/CAD_STANDARD.json').read_text());self.assertTrue(set(cfg['layers'])<=set(l.dxf.name for l in doc.layers));self.assertFalse(doc.layers.get('VIEWPORT').dxf.plot)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'test.dxf';doc.saveas(p);a=ezdxf.readfile(p).audit();self.assertFalse(a.errors or a.fixes)
    def test_legend_blocks(self):
        doc=build();lay=doc.layouts.get('A0_SMT_PROFILE');refs=[e for e in lay.query('INSERT') if e.dxf.name.startswith('PP_LEGEND_')];self.assertEqual(len(refs),10);self.assertTrue(all(len(doc.blocks.get(e.dxf.name))>0 for e in refs))
    def test_dimension_known_length(self):
        doc=build();m=doc.modelspace();dim=m.add_linear_dim(base=(0,10000),p1=(0,0),p2=(7500,0),angle=0,dimstyle='PP_METRES',dxfattribs={'layer':'DIMENSION'});dim.render();self.assertAlmostEqual(dim.dimension.get_measurement(),7500);block=doc.blocks.get(dim.dimension.dxf.geometry);values=[t.dxf.text for t in block.query('MTEXT TEXT')];self.assertTrue(any('7.5' in v for v in values),values)
if __name__=='__main__':unittest.main(verbosity=2)
