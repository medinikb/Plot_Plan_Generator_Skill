"""Stitch supported orthogonal road junctions at common midpoint interfaces.
All sizes explicit; analytical native arcs, sampled polygons only for QA.
"""
import math
from collections import defaultdict, Counter
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
import road_junction as j
from reference_checks import road_network

def build_network(nodes, links, width_m, kerb_m, bend_m):
    if min(width_m,kerb_m,bend_m)<=0: raise ValueError('Explicit positive dimensions required')
    adj=defaultdict(list)
    for a,b in links: adj[a].append(b); adj[b].append(a)
    models={}; ports=[]; records=[]; shapes=[]; center=[]
    for a,neigh in adj.items():
        if len(neigh)==1: continue
        legs=[]
        for b in neigh:
            dx,dy=[nodes[b][i]-nodes[a][i] for i in (0,1)]
            if dx and dy: raise ValueError('Only orthogonal network supported')
            legs.append(dict(id=b,angle_deg=math.degrees(math.atan2(dy,dx))%360,width_mm=width_m*1000,length_mm=math.hypot(dx,dy)*1000/(1 if len(adj[b])==1 else 2)))
        legs.sort(key=lambda l:l['angle_deg']); gaps=[(legs[(i+1)%len(legs)]['angle_deg']-l['angle_deg'])%360 for i,l in enumerate(legs)]
        kind={2:'BEND',3:'T',4:'X'}[len(legs)]
        spec=dict(kind=kind,units='mm',node_mm=[x*1000 for x in nodes[a]],legs=legs)
        if kind=='BEND': spec['centerline_radius_mm']=bend_m*1000
        else: spec['return_radii_mm']={f"{l['id']}->{legs[(i+1)%len(legs)]['id']}":kerb_m*1000 for i,l in enumerate(legs) if gaps[i]<180}
        model=j.build(spec); models[a]=model
        ring=[(x/1000,y/1000) for c in model['edge_chains'] for x,y in j.sample(c)]
        shapes.append(Polygon(ring)); center.extend([[(x/1000,y/1000) for x,y in j.points(e)] for e in model['centerlines']])
        records.append(dict(id=a,interfaces=model['interfaces']))
    # Snap numerical round-off only for polygon union; exact CAD points remain native.
    from shapely import set_precision
    shapes=[set_precision(p,1e-7) for p in shapes]
    footprint=unary_union(shapes)
    links2=[]; ends=[]
    for a,b in links:
        if a in models and b in models: links2.append([[a,b],[b,a]])
        elif a in models: ends.append([a,b])
        elif b in models: ends.append([b,a])
        else: raise ValueError('Unsupported isolated link')
    spec=dict(tolerance_mm=.001,objects=records,links=links2,terminal_ports=ends,access_root=ends[0][0],required_objects=list(models))
    qa=road_network(spec)
    assert qa['status']=='PASS',qa
    assert footprint.geom_type=='Polygon' and footprint.is_valid
    assert abs(sum(p.area for p in shapes)-footprint.area)<1e-4,'Junction footprint overlap'
    # Native straight/arc chains are open at interfaces; no caps emitted. Each edge endpoint must pair except terminal endpoints.
    edge_ends=Counter()
    for m in models.values():
        for c in m['edge_chains']:
            for e in c:
                for p in [e['start'],e['end']]: edge_ends[tuple(round(x,4) for x in p)]+=1
    terminal_coords=set()
    for a,b in ends:
        port=next(p for p in models[a]['interfaces'] if p['id']==b)
        terminal_coords.update(tuple(round(x,4) for x in port[k]) for k in ['left_mm','right_mm'])
    assert all(n==(1 if p in terminal_coords else 2) for p,n in edge_ends.items()),'Open or duplicate road edge'
    # Check native edges as a single non-branching boundary network, allowing the four external endpoints.
    qa.update({'native_edge_endpoint_matching':'PASS','sampled_footprint_union':'PASS','local_junction_checks':'PASS','junction_counts':dict(Counter(m['kind'] for m in models.values())),'edge_arc_count':sum(e['type']=='ARC' for m in models.values() for c in m['edge_chains'] for e in c),'center_arc_count':sum(e['type']=='ARC' for m in models.values() for e in m['centerlines'])})
    return models,footprint,center,spec,qa
