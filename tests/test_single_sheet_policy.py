import sys,unittest,inspect
from pathlib import Path
import ezdxf
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from adaptive_sheet import recommend,recommend_new_project,study_size_screen,validate_single_layout,reflow_study
class TestSingleSheetPolicy(unittest.TestCase):
    def test_no_split_recommendation(self):
        with self.assertRaisesRegex(ValueError,'prohibited'):
            recommend(30000,20000,500,panel=(140,90),legend=(80,50),allow_continuation=True)
    def test_no_split_new_project(self):
        with self.assertRaisesRegex(ValueError,'prohibited'):
            recommend_new_project({'500':[30000,20000]},panel=(140,90),legend=(80,50),allow_continuation=True)
    def test_no_split_adapter(self):
        with self.assertRaisesRegex(ValueError,'mandatory'):
            reflow_study('unneeded.dxf','unneeded',single_sheet=False)
    def test_default_single(self):
        self.assertTrue(inspect.signature(reflow_study).parameters['single_sheet'].default)
    def test_full_data_A1_impossible_existing_envelopes(self):
        for w,h,s in ((814744,562394,1000),(466180,682243,1250),(471180,663243,1250)):
            rows={r['sheet']:r['status'] for r in study_size_screen(w,h,s)['sizes']}
            self.assertEqual(rows['A1'],'AREA_INSUFFICIENT');self.assertEqual(rows['A0'],'REQUIRES_PACKING_CHECK')
    def test_one_populated_layout(self):
        doc=ezdxf.new();doc.layout().add_text('all schedules');self.assertEqual(validate_single_layout(doc),doc.layout().name)
        doc.layouts.new('SECOND').add_text('other schedule')
        with self.assertRaisesRegex(ValueError,'Exactly one'):validate_single_layout(doc)
    def test_empty_layout_not_sheet(self):
        doc=ezdxf.new();doc.layout().add_text('complete');doc.layouts.new('EMPTY');self.assertEqual(validate_single_layout(doc),doc.layout().name)
    def test_no_implicit_panels(self):
        with self.assertRaises(TypeError):recommend(30000,20000,500)
    def test_small_full_panel_candidate(self):
        r=recommend(30000,20000,500,panel=(140,90),legend=(80,50));self.assertEqual(r['selected']['sheet'],'A3');self.assertFalse(r['selected']['continuation_allowed']);self.assertEqual(r['status'],'FITS_SINGLE_SHEET_ENVELOPES')
