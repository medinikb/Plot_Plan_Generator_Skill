import sys, unittest, tempfile, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from study import scope, fingerprint, one_file
class StudyGateTests(unittest.TestCase):
    def test_scope_dimensions_not_just_area(self):
        def m(w,h):return {'facilities':[{'id':'X','category':'building','polygon':[[0,0],[w,0],[w,h],[0,h]]}]}
        self.assertNotEqual(scope(m(10,20)),scope(m(5,40)))
        self.assertEqual(scope(m(10,20)),scope(m(20,10)))
    def test_rigid_translation_not_distinct(self):
        def m(dx):return {'facilities':[{'id':'A','category':'tank','circle':[dx,0,10]},{'id':'B','category':'tank','circle':[dx+50,0,10]}]}
        self.assertEqual(fingerprint(m(0)),fingerprint(m(100)))
    def test_missing_or_multiple_native_files_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            with self.assertRaises(ValueError):one_file(p,'.dxf')
            (p/'one.dxf').touch();(p/'two.dxf').touch()
            with self.assertRaises(ValueError):one_file(p,'.dxf')
    def test_legacy_schematic_requires_explicit_opt_in(self):
        r=subprocess.run([sys.executable,str(ROOT/'scripts/generate.py'),str(ROOT/'examples/demo.json')],capture_output=True,text=True)
        self.assertNotEqual(r.returncode,0);self.assertIn('Legacy SVG only',r.stderr)
if __name__=='__main__':unittest.main()
