"""Free-boundary sizing, explicit owner road setback and residual land screening.
All geometry in metres. Numerical candidate screening is NOT engineering release.
"""
import math
from shapely.geometry import Polygon, Point, box, shape, mapping
from shapely.ops import unary_union, nearest_points

SCALES=(100,200,250,500,800,1000,1250,1500,2000,2500,5000)

def select_scale(width,height,viewport=(900,650),margin_m=20):
    if min(width,height,*viewport)<=0 or margin_m<0:raise ValueError('Positive dimensions required')
    need=max((width+2*margin_m)*1000/viewport[0],(height+2*margin_m)*1000/viewport[1]);
    for s in SCALES:
        if s>=need:return s
    raise ValueError('HOLD: no approved single-sheet scale fits; consider a larger approved format or readable scale')

def physical(f):
    if 'circle' in f:return Point(f['circle'][:2]).buffer(f['circle'][2]/2,quad_segs=64)
    return Polygon(f['polygon'])

def battery_limits(model):
    # All registered standalone facility footprints and outer dyke limits for this owner study.
    # Tank shells inside dykes are not separate road battery limits.
    dykes=model.get('dykes',[]);ids={d['id'] for d in dykes}
    blocks={d['id']:Polygon(d.get('battery_limit_polygon',d['polygon'])) for d in dykes}
    for f in model['facilities']:
        if f['category'] in ('boundary','rail_stabling') or f.get('dyke') in ids:continue
        blocks[f['id']]=Polygon(f['battery_limit_polygon']) if f.get('battery_limit_polygon') else physical(f)
    return blocks

def road_setbacks(model,minimum=15):
    if not math.isfinite(minimum) or minimum<0:raise ValueError('Invalid setback')
    if not model.get('road_footprint'):return [{'id':'ROAD-FOOTPRINT','status':'HOLD','required_m':minimum,'actual_m':None,'margin_m':None,'source':'Owner 15 m criterion; OISD-118 T1 N1 where applicable'}]
    road=shape(model['road_footprint']);assert road.is_valid and not road.is_empty
    rows=[]
    for tag,g in battery_limits(model).items():
        a=g.distance(road);p,q=nearest_points(g,road)
        rows.append(dict(id=tag,status='MEETS_NUMERIC' if a>=minimum-1e-7 else 'FAIL',required_m=minimum,actual_m=a,margin_m=a-minimum,battery_point=list(p.coords[0]),road_point=list(q.coords[0]),source='Owner 15 m criterion; OISD-118 Table 1 Note 1 for process units; approved driveway exceptions separately reviewed'))
    return rows

def residual_candidates(model,road_clearance=15,facility_buffer=15,site_buffer=20,min_side=15):
    # Do not expand land to manufacture reserve. Only vacant closed road cells.
    # A geometric envelope, not a future-facility-specific safety approval.
    road=shape(model['road_footprint']);boundary=next(physical(f) for f in model['facilities'] if f['category']=='boundary')
    occupied=unary_union([physical(f) for f in model['facilities'] if f['category']!='boundary']+[Polygon(d['polygon']) for d in model.get('dykes',[])])
    polys=[road] if road.geom_type=='Polygon' else list(road.geoms);out=[]
    for p in polys:
        for ring in p.interiors:
            cell=Polygon(ring)
            if occupied.intersection(cell).area>1e-6:continue
            g=cell.difference(road.buffer(road_clearance)).intersection(boundary.buffer(-site_buffer)).difference(occupied.buffer(facility_buffer))
            for v in ([g] if g.geom_type=='Polygon' else getattr(g,'geoms',[])):
                if v.is_empty or v.geom_type!='Polygon':continue
                a,b,c,d=v.bounds
                if min(c-a,d-b)<min_side:continue
                # Verify a simple usable rectangular core, rather than counting narrow residual strips.
                x,y=v.representative_point().coords[0];half=min_side/2
                if not v.covers(box(x-half,y-half,x+half,y+half)):continue
                out.append(dict(id=f'FUT-{len(out)+1:02}',area_m2=v.area,bounds_m=[a,b,c,d],polygon=mapping(v),status='HOLD - future facility type / OISD / access not defined',minimum_core_m=min_side))
    return sorted(out,key=lambda x:-x['area_m2'])
