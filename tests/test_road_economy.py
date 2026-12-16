import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from road_economy import graph_data,removable_paths
from adaptive_topology import cell_edges
class TestRoadEconomy(unittest.TestCase):
 def test_detect_loop_paths(self):
  s=cell_edges(0,0,60,60)+cell_edges(60,0,120,60)
  e,p=removable_paths(s);self.assertEqual(len(p),3)
 def test_bridge_length(self):
  s=cell_edges(0,0,60,60)+[((0,0),(-50,0))];self.assertAlmostEqual(graph_data(s)[-1],50)
 def test_disconnected_rejected(self):
  with self.assertRaises(ValueError):graph_data([((0,0),(10,0)),((20,0),(30,0))])
 def test_dead_end_is_distinct(self):
  s=cell_edges(0,0,60,60)+[((0,0),(-50,0))];self.assertEqual(graph_data(s)[3],{(-50.,0.)})
