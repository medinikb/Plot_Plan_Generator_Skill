import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from shared_corridor import review_parallel_corridors
from adaptive_topology import cell_edges
class TestSharedCorridor(unittest.TestCase):
 def base(self,roads,blocks=()):
  return {'road_width_m':8,'road_segments_m':roads,'facilities':[{'id':str(i),'category':'warehouse','polygon':g} for i,g in enumerate(blocks)]}
 def test_empty_parallel(self):
  m=self.base([[(0,0),(100,0)],[(0,29),(100,29)]])
  r=review_parallel_corridors(m);self.assertEqual(r['status'],'REVIEW');self.assertEqual(r['findings'][0]['clear_gap_m'],21)
 def test_real_block_between_roads(self):
  m=self.base([[(0,0),(100,0)],[(0,70),(100,70)]],[[(15,20),(85,20),(85,50),(15,50)]])
  self.assertEqual(review_parallel_corridors(m)['status'],'NO_FLAGS')
 def test_shared_boundary(self):
  m=self.base(cell_edges(0,0,100,100)+cell_edges(100,0,200,100));self.assertEqual(review_parallel_corridors(m)['status'],'NO_FLAGS')
 def test_collinear_merge(self):
  m=self.base([[(0,0),(20,0)],[(20,0),(40,0)],[(0,30),(40,30)],[(20,0),(20,-40)]])
  self.assertEqual(review_parallel_corridors(m)['findings'][0]['empty_overlap_length_m'],40)
 def test_missing_is_hold(self):
  self.assertEqual(review_parallel_corridors(self.base([]))['status'],'HOLD')
 def test_partial_obstruction(self):
  m=self.base([[(0,0),(100,0)],[(0,30),(100,30)]],[[(40,10),(60,10),(60,20),(40,20)]])
  self.assertEqual(len(review_parallel_corridors(m)['findings']),2)
