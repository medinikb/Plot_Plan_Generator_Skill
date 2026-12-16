import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from sheet_template import build
from controlled_title_block import draw, BANDS, X0, X1
from schedule_layout import paper_line_collisions, inside
class TitleBlockTests(unittest.TestCase):
    def setUp(self):
        self.doc=build(1250);self.space=self.doc.layouts.get('A0_SMT_PROFILE')
        for e in list(self.space):self.space.delete_entity(e)
        self.kw=dict(project='MARKETING TERMINAL',unit='MARKETING TERMINAL',title_lines=['OVERALL PLOT PLAN (CONCEPTUAL)','OPTION A'],drawing_no='DEMO-001',revision='01',sheet='1 of 1',scale='1:1250',date='2026-12-07',description='Title block / sheet formatting',screening=['Release status: HOLD'],notes=['Engineering review required.'],land=['Land: 502,440 m2'],references=[('STUDY GEOMETRY / MODEL','HOLD')])
    def test_native_cells_and_clearance(self):
        r=draw(self.space,**self.kw);self.assertTrue(all(inside(c['bounds'],c['cell'],3,1) for c in r['cells']));self.assertFalse(paper_line_collisions(self.doc)['collisions']);self.assertFalse(list(self.space.query('IMAGE')))
    def test_bands_contiguous(self):
        v=sorted(BANDS.values());self.assertEqual(v[0][0],20);self.assertEqual(v[-1][1],813);self.assertTrue(all(a[1]==b[0] for a,b in zip(v,v[1:])))
    def test_overflow_rolls_back(self):
        self.kw['drawing_no']='X'*200
        with self.assertRaises(ValueError):draw(self.space,**self.kw)
        self.assertEqual(len(self.space),0)
    def test_no_fabricated_signatures(self):
        r=draw(self.space,**self.kw);s=[c['text'] for c in r['cells']];self.assertIn('OWNER HOLD',s);self.assertIn('ENGINEERING DRAFT',s);self.assertIn('HOLD',s);self.assertIn('1:1250',s);self.assertIn('01',s)
    def test_note_overflow(self):
        self.kw['notes']=['note']*50
        with self.assertRaises(ValueError):draw(self.space,**self.kw)
        self.assertEqual(len(self.space),0)
if __name__=='__main__':unittest.main()
