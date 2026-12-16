import unittest,tempfile
from pathlib import Path
import ezdxf
from drafting_profile import add_text,install,text_attrs,dimension_overrides,audit,PROFILE
from sheet_template import build
from drafting_specimen import generate
class DraftingTests(unittest.TestCase):
    def test_scale(self):
        for s in (500,800,1000,1500):
            self.assertEqual(text_attrs('tag',s)['height']/s,3.5)
            self.assertEqual(text_attrs('secondary',s)['height']/s,2.5)
    def test_preserve_colour(self):
        d=build();l=d.layers.get('ROAD_EDGE');l.rgb=(69,85,100);l.dxf.lineweight=13;install(d);self.assertEqual(l.rgb,(69,85,100));self.assertEqual(l.dxf.lineweight,50)
    def test_text_native(self):
        d=build();m=d.modelspace();e=add_text(m,'P-01',(0,0),'tag',800,center=True);self.assertEqual(e.dxf.style,'PP_BOLD');self.assertEqual(e.dxf.height,2800);self.assertEqual(e.dxf.lineweight,-1)
    def test_width_hierarchy(self):
        w=PROFILE['weights'];self.assertGreater(w['PLOT_BOUNDARY'],w['TANK_MS']);self.assertGreater(w['TANK_MS'],w['BUILDING']);self.assertGreater(w['BUILDING'],w['EQUIPMENT']);self.assertGreater(w['EQUIPMENT'],w['DIMENSION']);self.assertGreater(w['DIMENSION'],w['GRID'])
    def test_audit_rejects_undersize_override(self):
        d=build();m=d.modelspace();e=add_text(m,'P-01',(0,0),'tag',800);e.dxf.height=500;e.dxf.lineweight=70;r=audit(d,800);self.assertTrue(any('below 2.5' in e for e in r['errors']));self.assertTrue(any('override' in e for e in r['errors']))
    def test_overlap_hold(self):
        d=build();m=d.modelspace();add_text(m,'TEST LABEL',(0,0),'tag',800);add_text(m,'TEST LABEL',(0,0),'tag',800);r=audit(d,800);self.assertTrue(r['potential_text_overlaps']);self.assertEqual(r['status'],'HOLD')
    def test_dimension_native_roundtrip(self):
        with tempfile.TemporaryDirectory() as t:
            for s in (500,800,1500):
                r=generate(Path(t)/f'specimen-{s}.dxf',s);self.assertEqual(r['errors'],[]);self.assertEqual(r['dimension_measurement_mm'],8000);self.assertEqual(r['dxf_database_errors'],0)
if __name__=='__main__':unittest.main()
