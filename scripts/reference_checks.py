#!/usr/bin/env python3
"""Canonical register checks, not CAD extraction or engineering approval."""
import argparse,json,math
from pathlib import Path
from collections import Counter,defaultdict
from shapely.geometry import Polygon
from shapely.ops import unary_union

def pt(p):
    if len(p)!=2 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in p): raise ValueError('Invalid coordinate')
    return tuple(p)

def land(nodes):
    ids=[n['id'] for n in nodes]; xy=[pt(n['xy_mm']) for n in nodes]
    if len(xy)<3 or len(set(ids))!=len(ids) or len(set(xy))!=len(xy): raise ValueError('Land nodes must be unique, ordered, unclosed list of at least 3')
    p=Polygon(xy)
    if not p.is_valid or p.area<=0: raise ValueError('Invalid land polygon')
    orient=1 if p.exterior.is_ccw else -1
    lengths=[]; angles=[]
    for i,b in enumerate(xy):
        a=xy[i-1]; c=xy[(i+1)%len(xy)]; u=(b[0]-a[0],b[1]-a[1]); v=(c[0]-b[0],c[1]-b[1]); turn=math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0],u[0]*v[0]+u[1]*v[1]))
        lengths.append({'from':ids[i],'to':ids[(i+1)%len(ids)],'length_m':math.dist(b,c)/1000})
        angles.append({'node':ids[i],'interior_deg':180-orient*turn})
    return p,{'area_m2':p.area/1e6,'area_acres':p.area/1e6/4046.8564224,'perimeter_m':p.length/1000,'segments':lengths,'angles':angles,'angle_sum_deg':sum(a['interior_deg'] for a in angles)}

def road_network(spec):
    tol=spec['tolerance_mm'];
    if not isinstance(tol,(int,float)) or isinstance(tol,bool) or not math.isfinite(tol) or tol<=0: raise ValueError('Positive approved interface tolerance required')
    ports={}; owners={}; graph=defaultdict(set)
    for obj in spec['objects']:
        oid=obj['id']
        if oid in graph: raise ValueError('Duplicate road object')
        graph[oid]=set()
        for port in obj['interfaces']:
            key=(oid,port['id'])
            if key in ports: raise ValueError('Duplicate port')
            l,c,r=[pt(port[k]) for k in ('left_mm','center_mm','right_mm')]
            w=port['width_mm']
            if not isinstance(w,(int,float)) or isinstance(w,bool) or not math.isfinite(w) or w<=0 or abs(math.dist(l,r)-w)>tol or math.dist(c,((l[0]+r[0])/2,(l[1]+r[1])/2))>tol: raise ValueError('Invalid road interface width/centre')
            ports[key]=(l,c,r,w); owners[key]=oid
    used=set(); mismatches=[]
    for link in spec['links']:
        a,b=map(tuple,link)
        if a not in ports or b not in ports or a==b or a[0]==b[0] or a in used or b in used: raise ValueError('Unknown, same-object or multiply connected interface')
        used.update((a,b)); l,c,r,w=ports[a]; L,C,R,W=ports[b]
        err=max(math.dist(l,R),math.dist(r,L),math.dist(c,C),abs(w-W))
        if err>tol: mismatches.append({'a':a,'b':b,'max_error_mm':err})
        else: graph[a[0]].add(b[0]); graph[b[0]].add(a[0])
    terminals={tuple(v) for v in spec.get('terminal_ports',[])}
    if not terminals<=set(ports) or terminals & used: raise ValueError('Invalid or already linked terminal port')
    dangling=sorted(set(ports)-used-terminals)
    root=spec['access_root']; required=set(spec['required_objects'])
    if root not in graph or not required<=set(graph): raise ValueError('Unknown access root/required road object')
    seen=set(); todo=[root]
    while todo:
        v=todo.pop()
        if v not in seen: seen.add(v); todo.extend(graph[v]-seen)
    unreachable=sorted(required-seen)
    return {'status':'FAIL' if mismatches or dangling or unreachable else 'PASS','mismatches':mismatches,'dangling_ports':dangling,'unreachable':unreachable,'reachable':sorted(seen),'scope':'declared interfaces and object graph only; no internal geometry, tangent heading, vehicle or swept-path verification'}

def review(data):
    if data.get('model_units')!='mm': raise ValueError('model_units=mm required')
    out={'checks':{},'holds':[],'not_checked':['CAD-to-register reconciliation','survey accuracy','full CAD topology and visual quality','engineering compliance and swept paths']}; checks=out['checks']
    p=None
    if 'land_nodes' in data:
        p,result=land(data['land_nodes']);out['land']=result;checks['land']='PASS'
    else: out['holds'].append('Land coordinates missing');checks['land']='HOLD'
    if 'green_belts_mm' in data and p is not None:
        ps=[Polygon([pt(x) for x in ring]) for ring in data['green_belts_mm']]
        if any(not g.is_valid or g.area<=0 for g in ps): raise ValueError('Invalid green belt polygon')
        g=unary_union(ps); outside=g.difference(p).area; a=g.area/1e6
        out['green_belt']={'area_m2':a,'area_acres':a/4046.8564224,'outside_land_m2':outside/1e6,'percent':100*g.intersection(p).area/p.area};checks['green_belt']='PASS' if outside<=1e-6 else 'FAIL'
    else: checks['green_belt']='NOT CHECKED'
    if 'tanks' in data:
        tanks=data['tanks']; ids=[t['id'] for t in tanks]; tags=[t['tag'].strip().upper() for t in tanks]; counts=Counter(); capacity=defaultdict(float)
        if len(set(ids))!=len(ids) or len(set(tags))!=len(tags) or not all(tags): raise ValueError('Duplicate or blank tank identity')
        for t in tanks:
            status=t['status'].upper()
            if status not in ('EXISTING','NEW','FUTURE'): raise ValueError('Unknown tank status')
            counts[status]+=1
            for field in ('service','flash_point_class','stored_capacity_m3','size','roof_type','farm','source'):
                if t.get(field) in (None,''): out['holds'].append(f"{t['tag']}: {field} missing")
            cap=t.get('stored_capacity_m3')
            if cap is not None:
                if isinstance(cap,bool) or not isinstance(cap,(int,float)) or not math.isfinite(cap) or cap<0: raise ValueError('Invalid capacity')
                capacity[status]+=cap
        out['tank_schedule']={'counts':{s:counts[s] for s in ('EXISTING','NEW','FUTURE')},'known_capacity_m3':dict(capacity),'rows':tanks};checks['tanks']='HOLD' if any(h.split(':')[0] in tags or any(h.startswith(t['tag']+':') for t in tanks) for h in out['holds']) else 'PASS'
    else: checks['tanks']='NOT CHECKED'
    if 'road_network' in data: out['road_network']=road_network(data['road_network']);checks['roads']=out['road_network']['status']
    else: checks['roads']='NOT CHECKED'
    out['status']='FAIL' if 'FAIL' in checks.values() else 'HOLD' if out['holds'] else 'PASS_SCOPED'
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    try: out=review(json.loads(a.input.read_text()))
    except (ValueError,KeyError,TypeError) as e: out={'status':'FAIL','error':str(e)}
    text=json.dumps(out,indent=2)+'\n';print(text,end='')
    if a.output:a.output.write_text(text)
    return int(out['status'] in ('FAIL','HOLD'))
if __name__=='__main__':raise SystemExit(main())
