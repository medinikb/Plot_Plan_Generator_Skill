import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import ezdxf
from road_annotation import suppress,road_radius_dimensions
class RoadAnnotationTest(unittest.TestCase):
    def test_only_road_radial_dimensions_removed(self):
        d=ezdxf.new();m=d.modelspace();d.layers.new('ROAD_EDGE');m.add_arc((0,0),6000,0,90,dxfattribs={'layer':'ROAD_EDGE'})
        for c,r in [((0,0),6000),((20000,0),6000)]:m.add_radius_dim(center=c,radius=r,angle=45).render()
        m.add_diameter_dim(center=(0,0),radius=6000,angle=45).render()
        m.add_linear_dim(base=(0,100),p1=(0,0),p2=(8000,0)).render()
        self.assertEqual(len(suppress(d)),1);self.assertFalse(road_radius_dimensions(d));self.assertEqual(sorted(e.dimtype for e in m.query('DIMENSION')),[0,3,4]);self.assertEqual(len(m.query('ARC')),1)
    def test_note_width_preserved(self):
        d=ezdxf.new();p=d.layout();e=p.add_text('Road width 8 m; kerb R6 m; bend R12 m');suppress(d);self.assertEqual(e.dxf.text,'Road width 8 m')
