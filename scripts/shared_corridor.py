"""Detect avoidable parallel corridors on orthogonal local road geometry.
Owner drafting/optimization review, not a statutory road-spacing standard.
Never deletes roads automatically; redesign and repeat all safety/access checks.
"""
from itertools import combinations
from shapely.geometry import box
from adaptive_topology import road_graph
from plot_compaction import battery_limits

def review_parallel_corridors(model, segments=None, max_clear_gap_m=65., min_empty_overlap_m=25.):
    if segments is None: segments=model.get('road_segments_m')
    if not segments and model.get('road_topology'):
        t=model['road_topology']; segments=[(t['nodes_m'][a],t['nodes_m'][b]) for a,b in t['links']]
    if not segments: return {'status':'HOLD','reason':'Explicit road centerlines unavailable','findings':[]}
    width=float(model['road_width_m'])
    if min(width,max_clear_gap_m,min_empty_overlap_m)<=0: raise ValueError('Positive screening parameters required')
    nodes,links=road_graph(segments)
    # Coalesce collinear intervals even at junctions: one uninterrupted collector.
    axes={}
    for a,b in links:
        p,q=nodes[a],nodes[b]; horizontal=p[1]==q[1]
        k=(horizontal,p[1] if horizontal else p[0]);i=0 if horizontal else 1
        axes.setdefault(k,[]).append(sorted((p[i],q[i])))
    spans=[]
    for (h,t),intervals in sorted(axes.items()):
        merged=[]
        for a,b in sorted(intervals):
            if merged and a<=merged[-1][1]+1e-7:merged[-1][1]=max(b,merged[-1][1])
            else:merged.append([a,b])
        spans.extend((h,t,a,b) for a,b in merged)
    blocks=battery_limits(model);findings=[]
    for (h,t,a,b),(h2,u,c,d) in combinations(spans,2):
        if h!=h2:continue
        low,high=sorted((t,u));gap=high-low-width;left,right=max(a,c),min(b,d)
        if not 0<gap<=max_clear_gap_m or right-left<min_empty_overlap_m:continue
        strip=box(left,low+width/2,right,high-width/2) if h else box(low+width/2,left,high-width/2,right)
        occupied=[]
        for geom in blocks.values():
            g=geom.intersection(strip)
            if g.area<=1e-7:continue
            bounds=g.bounds;i=0 if h else 1;occupied.append((bounds[i],bounds[i+2]))
        # Subtract occupied projections: keep empty contiguous lengths only.
        cursor=left;empty=[]
        for s,e in sorted(occupied):
            if s>cursor:empty.append((cursor,s))
            cursor=max(cursor,e)
        if cursor<right:empty.append((cursor,right))
        for s,e in empty:
            if e-s+1e-7<min_empty_overlap_m:continue
            findings.append({'axis':'X' if h else 'Y','centerline_offsets_m':[low,high],'clear_gap_m':gap,'empty_overlap_start_m':s,'empty_overlap_end_m':e,'empty_overlap_length_m':e-s,'status':'REVIEW_SHARED_CORRIDOR','reason':'No intervening registered battery limit; consolidate or justify independent access need'})
    return {'status':'REVIEW' if findings else 'NO_FLAGS','max_clear_gap_m':max_clear_gap_m,'min_empty_overlap_m':min_empty_overlap_m,'findings':findings,'scope':'orthogonal equal-width centerlines; owner heuristic, not proof of redundancy or regulatory compliance'}
