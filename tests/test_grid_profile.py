import unittest,tempfile
from pathlib import Path
import ezdxf
from sheet_template import build
from grid_profile import apply,audit,prepare_export
class GridTests(unittest.TestCase):
    def test_scale_roundtrip(self):
        for scale in (500,800,1250,1500,2000):
            d=build(scale);m=d.modelspace();m.add_line((0,0),(50000,0),dxfattribs={'layer':'GRID'});m.add_line((0,0),(50000,0),dxfattribs={'layer':'ROAD_EDGE'});apply(d,scale)
            with tempfile.TemporaryDirectory() as td:
                f=Path(td)/'x.dxf';d.saveas(f);r=ezdxf.readfile(f);self.assertEqual(audit(r,scale)['status'],'PASS');self.assertEqual(r.modelspace().query('LINE[layer=="ROAD_EDGE"]')[0].dxf.ltscale,1)
    def test_reject_old_grid(self):
        d=build(1250);d.modelspace().add_line((0,0),(50000,0),dxfattribs={'layer':'GRID'});apply(d,1250);d.modelspace().query('LINE[layer=="GRID"]')[0].dxf.ltscale=1;self.assertEqual(audit(d,1250)['status'],'FAIL')
    def test_legend_and_export(self):
        d=build(1250);d.modelspace().add_line((0,0),(50000,0),dxfattribs={'layer':'GRID'});p=d.layouts.get('A0_SMT_PROFILE');l=p.add_line((0,0),(20,0),dxfattribs={'layer':'GRID'});apply(d,1250);self.assertEqual(l.dxf.ltscale,1);prepare_export(d,1250);self.assertEqual(d.modelspace().query('LINE[layer=="GRID"]')[0].dxf.ltscale,1)
