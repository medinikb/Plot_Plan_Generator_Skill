import unittest
from sheet_template import build
from schedule_layout import schedule,paper_line_collisions,inside,PADDING_X,PADDING_Y
from drafting_profile import audit,add_text

class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.doc=build(1250);self.space=self.doc.layouts.new('SCHEDULE_TEST')
    def make(self,**kw):
        p=dict(x=30,y=20,width=100,title='TANK SCHEDULE',heads=['TAG','QTY'],rows=[['MS-01','3']],widths=[70,30],row_height=8,title_height=12)
        return schedule(self.space,**(p|kw))
    def test_correct_cell_padding(self):
        r=self.make();self.assertEqual(len(r['cells']),5)
        for c in r['cells']:self.assertTrue(inside(c['bounds'],c['cell'],PADDING_X,PADDING_Y))
        self.assertEqual(paper_line_collisions(self.doc)['collisions'],[])
    def test_reject_original_frame_error(self):
        with self.assertRaisesRegex(ValueError,'sheet-frame'):self.make(x=22)
        self.assertEqual(len(list(self.space.query('TEXT'))),0)
    def test_reject_column_width_mismatch(self):
        with self.assertRaisesRegex(ValueError,'column mismatch'):self.make(widths=[20,30])
    def test_no_shrinking_to_fit(self):
        with self.assertRaisesRegex(ValueError,'Cell overflow'):self.make(rows=[['X'*100,'3']])
        self.assertEqual(len(list(self.space.query('TEXT'))),0)
    def test_detect_actual_text_line_overlap(self):
        self.make();self.space.add_line((34,20),(34,48),dxfattribs={'layer':'SCHEDULE'})
        r=paper_line_collisions(self.doc);self.assertTrue(r['collisions']);self.assertEqual(audit(self.doc,1250)['status'],'FAIL')
    def test_does_not_count_nonplot(self):
        self.make();self.space.add_line((34,20),(34,48),dxfattribs={'layer':'VIEWPORT'})
        self.assertEqual(paper_line_collisions(self.doc)['collisions'],[])
    def test_row_height_too_small(self):
        with self.assertRaisesRegex(ValueError,'Cell overflow'):self.make(row_height=3)
