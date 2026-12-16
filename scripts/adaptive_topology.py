"""V4.0 independent road-cell and staggered orthogonal network generation.
Geometry in metres. A numerical planning screen, not a swept-path design.
"""
from collections import defaultdict
from shapely.geometry import LineString,box,shape,Polygon
from shapely.ops import unary_union
from road_network_integrated import build_network
from plot_compaction import battery_limits


def road_graph(segments):
    """Node intersections, merge overlapping links, prune straight degree-2 nodes.
    No arbitrary dead ends: exactly two normal gate terminals in this study.
    """
    u=unary_union([LineString(s) for s in segments]);adj=defaultdict(set)
    for line in getattr(u,'geoms',[u]):
        cs=[tuple(round(t,7) for t in p) for p in line.coords]
        for a,b in zip(cs,cs[1:]):
            if a==b:continue
            if a[0]!=b[0] and a[1]!=b[1]:raise ValueError('Nonorthogonal segment')
            adj[a].add(b);adj[b].add(a)
    for p in list(adj):
        if p not in adj or len(adj[p])!=2:continue
        a,b=adj[p]
        if (a[0]==p[0]==b[0]) or (a[1]==p[1]==b[1]):
            adj[a].remove(p);adj[b].remove(p);adj[a].add(b);adj[b].add(a);del adj[p]
    ids={p:f'N{i}' for i,p in enumerate(sorted(adj))};nodes={v:k for k,v in ids.items()}
    links=[(ids[a],ids[b]) for a in sorted(adj) for b in sorted(adj[a]) if a<b]
    return nodes,links


def cell_edges(x0,y0,x1,y1):
    if x1<=x0 or y1<=y0:raise ValueError('Invalid road cell')
    p=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    return list(zip(p,p[1:]+p[:1]))


def side_clearance_report(model):
    """Report all four sides of each rectangular battery limit, not only the minimum.
    A direction without a directly facing road is reported as None, not as zero.
    For a dyke, all sides are required by the local-loop planning policy.
    Distance to road polygon along ray from side midpoint. Minimum exact geometry
    distance remains independently checked in plot_compaction. Curved corners and
    swept paths require separate engineering review.
    """
    road=shape(model['road_footprint']);bound=next(Polygon(f['polygon']) for f in model['facilities'] if f['category']=='boundary');span=2*max(bound.bounds[2]-bound.bounds[0],bound.bounds[3]-bound.bounds[1]);out=[]
    dykes={d['id'] for d in model['dykes']}
    for tag,g in battery_limits(model).items():
        x0,y0,x1,y1=g.bounds;cx=(x0+x1)/2;cy=(y0+y1)/2
        for side,p,v in [('WEST',(x0,cy),(-1,0)),('EAST',(x1,cy),(1,0)),('SOUTH',(cx,y0),(0,-1)),('NORTH',(cx,y1),(0,1))]:
            from shapely.geometry import Point
            r=LineString([p,(p[0]+v[0]*span,p[1]+v[1]*span)]);z=r.intersection(road)
            d=None if z.is_empty else Point(p).distance(z)
            out.append(dict(id=tag,side=side,actual_m=None if d is None else round(d,3),excess_over_15_m=None if d is None else round(d-15,3),dyke_side_required=tag in dykes,status='HOLD' if d is None and tag in dykes else 'FAIL' if d is not None and d<15-1e-6 else 'REVIEW_EXCESS' if d is not None and d>20.5 else 'MEETS_NUMERIC' if d is not None else 'NO_FACING_ROAD'))
    return out


def build_adaptive_network(segments,width=8,kerb=6,bend=12):
    nodes,links=road_graph(segments)
    result=build_network(nodes,links,width,kerb,bend)
    return nodes,links,*result
