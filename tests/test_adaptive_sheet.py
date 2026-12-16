import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from adaptive_sheet import recommend,recommend_new_project
class TestAdaptiveSheet(unittest.TestCase):
    def test_a1_portrait(self):
        r=recommend(466180,682243,1250,panel=(230,228),legend=(230,156))
        self.assertTrue(any(c['sheet']=='A1' and c['orientation']=='PORTRAIT' and c['mode']=='FOOTER' for c in r['alternatives']))
    def test_large_fixed_scale(self):
        r=recommend(814745,562394,1000,panel=(230,228),legend=(230,156));self.assertEqual(r['selected']['sheet'],'A0')
    def test_small_a3(self):
        r=recommend(30000,20000,500,panel=(140,90),legend=(80,50));self.assertEqual(r['selected']['sheet'],'A3')
    def test_a2(self):
        r=recommend(180000,110000,500,panel=(140,90),legend=(80,50));self.assertEqual(r['selected']['sheet'],'A2')
    def test_requested_too_small(self):
        self.assertEqual(recommend(800000,500000,1000,panel=(230,228),legend=(230,156),sheet='A3')['status'],'HOLD')
    def test_orientation_override(self):
        r=recommend(466180,682243,1250,panel=(230,228),legend=(230,156),orientation='LANDSCAPE');self.assertTrue(all(c['orientation']=='LANDSCAPE' for c in r['alternatives']))
    def test_new_project_readability(self):
        r=recommend_new_project({'500':[100000,80000],'1000':[100000,80000]},panel=(140,90),legend=(80,50),minimum_feature_mm=1500,minimum_printed_feature_mm=2.0,facility_count=3)
        self.assertEqual(r['selected']['scale'],500);self.assertEqual(r['rejected'][0]['scale'],1000)
    def test_invalid_input(self):
        with self.assertRaises(ValueError):recommend(-1,1,100,panel=(140,90),legend=(80,50))
    def test_count_not_size(self):
        args=dict(bounds_by_scale={'500':[30000,20000]},panel=(140,90),legend=(80,50))
        self.assertEqual(recommend_new_project(**args,facility_count=3)['selected'],recommend_new_project(**args,facility_count=30)['selected'])
if __name__=='__main__':unittest.main()
