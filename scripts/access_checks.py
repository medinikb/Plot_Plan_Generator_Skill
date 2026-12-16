"""Concept gate geometry checks. No statutory or swept-path certification."""
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union

def validate_access(boundary, road_paths, gates, road_width_m):
    site=Polygon(boundary)
    assert site.is_valid and site.area>0, 'Invalid site polygon'
    assert len(gates)==2 and {g['role'] for g in gates}=={'ENTRY','EXIT'}, 'Exactly one normal entry and exit required in this two-gate concept'
    assert len({g['id'] for g in gates})==2, 'Gate IDs must be unique'
    lines=[LineString(p) for p in road_paths]
    roads=unary_union([l.buffer(road_width_m/2,cap_style=2,join_style=1) for l in lines])
    assert roads.geom_type=='Polygon', 'Road network is disconnected'
    openings=[]
    for g in gates:
        segment=LineString(g['opening_m']); center=segment.interpolate(.5,normalized=True)
        assert abs(segment.length-g['width_m'])<1e-6 and g['width_m']>0, 'Gate width mismatch'
        assert site.boundary.buffer(1e-7).covers(segment), 'Gate is not on boundary'
        assert roads.buffer(1e-7).covers(segment), 'Gate not covered by road approach'
        assert any(l.distance(center)<1e-7 and l.intersection(site).length>1e-6 and l.difference(site).length>1e-6 for l in lines), 'No through approach at gate'
        openings.append(segment)
    assert openings[0].distance(openings[1])>0, 'Gate openings overlap'
    expected=unary_union(openings); actual=site.boundary.intersection(roads)
    assert expected.symmetric_difference(actual).length<1e-6, 'Unexpected or mismatched boundary road opening'
    return {'normal_entry_count':1,'normal_exit_count':1,'gate_openings_match_road_crossings':True,'connected_road_geometry':True,'emergency_access':'HOLD','external_road_approval':'HOLD','swept_path':'HOLD'}
