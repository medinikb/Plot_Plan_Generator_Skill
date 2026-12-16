"""V4.8: calculate gross rear residual from placed geometry, never a fixed percentage.
Inputs in metres; result is a planning envelope, not approved buildable land.
"""
import argparse, json, math
from pathlib import Path
from shapely.geometry import Polygon, Point, LineString, shape, mapping, box
from shapely.ops import unary_union
from shapely.affinity import affine_transform
from plot_compaction import physical
TOL=1e-6

def geom(raw):
    g=shape(raw) if isinstance(raw,dict) else Polygon(raw)
    if not g.is_valid or g.geom_type not in ('Polygon','MultiPolygon','GeometryCollection'):
        raise ValueError('Invalid polygon geometry')
    return g

def polygons(g):
    if g.geom_type=='Polygon':return [g] if g.area>TOL else []
    return [p for c in getattr(g,'geoms',[]) for p in polygons(c)]

def axis(model,boundary):
    line=LineString(model['terminal_siting']['frontage_segment_m'])
    if line.length<=TOL or not boundary.boundary.buffer(TOL).covers(line):raise ValueError('Valid surveyed normal-gate frontage required')
    a,b=line.coords[0],line.coords[-1];length=math.dist(a,b);n=(-(b[1]-a[1])/length,(b[0]-a[0])/length)
    p=line.interpolate(.5,normalized=True)
    if not boundary.covers(Point(p.x+.01*n[0],p.y+.01*n[1])):n=(-n[0],-n[1])
    if not boundary.covers(Point(p.x+.01*n[0],p.y+.01*n[1])):raise ValueError('Cannot establish inward frontage normal')
    return a,n

def calculate(model,boundary=None,origin=None,inward=None):
    fs=model['facilities'];bs=[f for f in fs if f['category']=='boundary']
    if boundary is None:
        if len(bs)!=1:raise ValueError('One actual legal parcel polygon required; area or landmark alone cannot establish shape')
        boundary=physical(bs[0])
    if not boundary.is_valid or boundary.area<=TOL:raise ValueError('Valid legal land polygon required')
    if origin is None or inward is None:origin,inward=axis(model,boundary)
    nx,ny=inward;length=math.hypot(nx,ny)
    if abs(length-1)>TOL:raise ValueError('Unit inward direction required')
    if not model.get('road_footprint'):raise ValueError('Actual current road footprint required (explicit empty geometry for no-road scope)')
    road=geom(model['road_footprint']).intersection(boundary)
    if model.get('road_berm_footprint'):road=road.union(geom(model['road_berm_footprint']).intersection(boundary))
    current=[]
    for f in fs+model.get('dykes',[]):
        if f.get('category')=='boundary':continue
        g=geom(f['battery_limit_polygon']) if f.get('battery_limit_polygon') else physical(f)
        if g.is_empty or not g.is_valid or not boundary.buffer(TOL).covers(g):raise ValueError('Invalid/outside site footprint: '+str(f.get('id')))
        current.append(g)
    if not current:raise ValueError('No placed facility inventory')
    for raw in model.get('current_operating_envelope_polygons',[]):
        g=geom(raw)
        if not boundary.buffer(TOL).covers(g):raise ValueError('Current operating envelope outside site')
        current.append(g)
    occupied=unary_union(current).intersection(boundary)
    excluded=unary_union([geom(p) for p in model.get('land_exclusion_polygons',[])]).intersection(boundary)
    # Project gate-inward axis onto local y, using actual current facility and road extent.
    # The rear cutoff conservatively includes the deepest current access/berm edge.
    ax,ay=origin;tx,ty=ny,-nx
    forward=[tx,ty,nx,ny,-tx*ax-ty*ay,-nx*ax-ny*ay]
    inverse=[tx,nx,ty,ny,ax,ay]
    loc=lambda g:affine_transform(g,forward)
    land=loc(boundary);used=loc(occupied.union(road));cut=used.bounds[3]
    x0,y0,x1,y1=land.bounds
    rear=land.intersection(box(x0-1,cut,x1+1,y1+1)) if cut<y1 else Polygon()
    rear=rear.difference(loc(excluded)).difference(used)
    parts=sorted(polygons(rear),key=lambda p:-p.area)
    # All valid rear parcels reported separately; no scattered side/front pockets counted.
    world=[affine_transform(p,inverse).intersection(boundary) for p in parts]
    world=[p for g in world for p in polygons(g)]
    future=unary_union(world);a=future.area
    current_zone=boundary.difference(future).area
    known_unavailable=occupied.union(road).union(excluded).area
    rawmin=model.get('future_minimum_percent')
    if rawmin is not None and (type(rawmin) not in (int,float) or not math.isfinite(rawmin) or not 0<=rawmin<=100):raise ValueError('Explicit future_minimum_percent must be in [0,100]')
    pct=100*a/boundary.area
    return dict(status='FAIL' if rawmin is not None and pct+1e-7<rawmin else 'GEOMETRIC_HOLD',policy='Calculated rear residual; no default minimum',land_m2=boundary.area,future_m2=a,future_pct=pct,largest_contiguous_m2=max((p.area for p in world),default=0),rear_cutoff_depth_m=cut,non_future_m2=current_zone,known_occupied_or_excluded_m2=known_unavailable,other_unallocated_m2=max(0,current_zone-known_unavailable),explicit_minimum_percent=rawmin,polygon=mapping(future) if a>TOL else None,parts=[dict(id=f'FUT-{i+1:02}',area_m2=p.area,polygon=mapping(p)) for i,p in enumerate(world)],holds=['Gross rear reserve only; verify future facility-specific setbacks, flood/drainage, ROW, access and land-use approvals','Known exclusion polygons must be provided; unknown constraints are not proof of available land','Current roads and berms excluded; pavement proxy if berm geometry missing'])

def apply(model,**kwargs):
    report=calculate(model,**kwargs);model['future_reserve_polygon']=report['polygon'];model['future_candidates']=report['parts'];model['future_land_report']=report;return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);p.add_argument('--updated-model',type=Path);args=p.parse_args();m=json.loads(args.model.read_text());r=apply(m);args.report.write_text(json.dumps(r,indent=2));
    if args.updated_model:args.updated_model.write_text(json.dumps(m,indent=2))
    print(f"Rear residual {r['future_m2']:,.2f} m2 ({r['future_pct']:.3f}%) | {r['status']}")
