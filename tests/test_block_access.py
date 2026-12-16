import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from shapely.geometry import box,LineString,mapping
from shapely.ops import unary_union
from block_access import review_block_access
from adaptive_topology import cell_edges
class TestBlockAccess(unittest.TestCase):
 def model(self,segments,group=False):
  def f(id,cat,g):return {'id':id,'category':cat,'polygon':list(g.exterior.coords)}
  return {'facilities':[f('A','lpg_shed',box(20,20,80,60)),f('B','lpg_mound',box(120,20,180,60))], 'road_width_m':8,'road_footprint':mapping(unary_union([LineString(s).buffer(4) for s in segments]))}
 def test_shared_oversized_cell_fails(self):
  r=review_block_access(self.model(cell_edges(0,0,200,80)));self.assertEqual([x['id'] for x in r if x['status']=='FAIL' and x['id'].endswith('-CELL')],['BA-A-CELL','BA-B-CELL'])
 def test_intermediate_road_resolves_enclosure(self):
  r=review_block_access(self.model(cell_edges(0,0,100,80)+cell_edges(100,0,200,80)));self.assertFalse(any(x['status']=='FAIL' for x in r));self.assertEqual(len([x for x in r if x['id'].endswith('-CELL') and x['status']=='MEETS_NUMERIC']),2)
 def test_open_loop_fails(self):
  r=review_block_access(self.model(cell_edges(0,0,200,80)[:3]));self.assertTrue(any(x['status']=='FAIL' and x['id']=='BA-B-CELL' for x in r))
 def test_intervening_facility_fails(self):
  r=review_block_access(self.model(cell_edges(0,0,200,80)));self.assertTrue(any(x['id']=='BA-A-EAST' and x['status']=='FAIL' for x in r))
 def test_required_group_cannot_be_merged(self):
  m=self.model(cell_edges(0,0,200,80));m['functional_road_blocks']=[{'id':'LPG','members':['A','B'],'approved':True}];self.assertEqual(review_block_access(m)[0]['status'],'FAIL')
 def test_missing_geometry_hold(self):
  m=self.model(cell_edges(0,0,200,80));m.pop('road_footprint');self.assertEqual(review_block_access(m)[0]['status'],'HOLD')
 def test_closed_cell_does_not_release_fire_routes(self):
  r=review_block_access(self.model(cell_edges(0,0,100,80)+cell_edges(100,0,200,80)));self.assertTrue(any(x['id']=='BA-FIRE-ROUTES' and x['status']=='HOLD' for x in r))
 def test_etp_omission_is_rejected(self):
  m=self.model(cell_edges(0,0,200,80)[:3]);m['facilities']=[dict(m['facilities'][0],category='etp')];r=review_block_access(m);self.assertTrue(any(x['id']=='BA-A-CELL' and x['status']=='FAIL' for x in r))
 def test_etp_closed_loop(self):
  m=self.model(cell_edges(0,0,100,80));m['facilities']=[dict(m['facilities'][0],category='etp')];r=review_block_access(m);self.assertFalse(any(x['status']=='FAIL' for x in r));self.assertTrue(any(x['id']=='BA-A-CELL' and x['status']=='MEETS_NUMERIC' for x in r))
