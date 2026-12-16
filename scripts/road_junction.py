#!/usr/bin/env python3
"""Generate isolated planar junction geometry in mm, with exact native DXF arcs.
Not a road network solver, swept-path tool or engineering approval engine.
"""
import argparse, json, math
from pathlib import Path
import ezdxf
from shapely.geometry import Polygon, LineString

ROOT=Path(__file__).resolve().parents[1]
EPS=1e-6

def add(a,b): return (a[0]+b[0],a[1]+b[1])
def sub(a,b): return (a[0]-b[0],a[1]-b[1])
def mul(a,k): return (a[0]*k,a[1]*k)
def dot(a,b): return a[0]*b[0]+a[1]*b[1]
def norm(a): return math.hypot(*a)
def left(a): return (-a[1],a[0])
def angle(a): return math.degrees(math.atan2(a[1],a[0]))%360

def positive(x,name):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<=0:
        raise ValueError(f'{name}: positive finite input required; engineering HOLD')
    return float(x)

def meet(n,m,h,k):
    d=n[0]*m[1]-n[1]*m[0]
    if abs(d)<EPS: raise ValueError('Parallel offset lines; unsupported geometry')
    return ((h*m[1]-n[1]*k)/d,(n[0]*k-h*m[0])/d)

def line(a,b):
    if norm(sub(a,b))<EPS: raise ValueError('Zero length edge or insufficient approach length')
    return dict(type='LINE',start=a,end=b)

def arc(a,b,q,r):
    if max(abs(norm(sub(a,q))-r),abs(norm(sub(b,q))-r))>EPS: raise ValueError('Radius mismatch')
    a0,b0=angle(sub(a,q)),angle(sub(b,q))
    ccw=(b0-a0)%360
    sweep=ccw if ccw<=180 else ccw-360
    if abs(sweep)<EPS: raise ValueError('Degenerate arc')
    return dict(type='ARC',start=a,end=b,center=q,radius=r,start_angle=a0,sweep=sweep)

def points(e):
    if e['type']=='LINE': return [e['start'],e['end']]
    n=max(2,math.ceil(abs(e['sweep'])/1.0)); q=e['center']; r=e['radius']
    return [e['start']]+[add(q,(r*math.cos(math.radians(e['start_angle']+e['sweep']*i/n)),r*math.sin(math.radians(e['start_angle']+e['sweep']*i/n)))) for i in range(1,n)]+[e['end']]

def sample(chain):
    out=[]
    for e in chain:
        if out and norm(sub(out[-1],e['start']))>EPS: raise ValueError('Disconnected edge chain')
        out.extend(points(e)[1:] if out else points(e))
    return out

def check_chain(chain):
    for a,b in zip(chain,chain[1:]):
        if norm(sub(a['end'],b['start']))>EPS: raise ValueError('Noncoincident edge endpoints')
        if a['type']!=b['type']:
            l,c=(a,b) if a['type']=='LINE' else (b,a)
            p=a['end']; v=sub(l['end'],l['start']); rad=sub(p,c['center'])
            if abs(dot(v,rad))/(norm(v)*norm(rad))>1e-9: raise ValueError('Nontangent arc')
    if not LineString(sample(chain)).is_simple: raise ValueError('Self-intersecting edge chain')

def build(spec):
    kind=spec['kind']; expected={'T':3,'X':4,'Y':3,'BEND':2}
    if kind not in expected or len(spec['legs'])!=expected[kind]: raise ValueError('Invalid junction type/leg count')
    if spec.get('units')!='mm': raise ValueError('Explicit units=mm required')
    node=tuple(spec.get('node_mm',[0,0]))
    if len(node)!=2 or not all(isinstance(x,(float,int)) and math.isfinite(x) for x in node): raise ValueError('Invalid node coordinates')
    legs=[]
    for l in spec['legs']:
        a=l['angle_deg']; w=positive(l['width_mm'],'road width'); length=positive(l['length_mm'],'approach length')
        if not isinstance(a,(float,int)) or not math.isfinite(a): raise ValueError('Invalid leg angle')
        a=a%360; u=(math.cos(math.radians(a)),math.sin(math.radians(a)))
        legs.append(dict(id=l['id'],a=a,u=u,n=left(u),h=w/2,L=length))
    legs.sort(key=lambda l:l['a']); n=len(legs)
    if len({l['id'] for l in legs})!=n: raise ValueError('Duplicate leg IDs')
    gaps=[(legs[(i+1)%n]['a']-l['a'])%360 for i,l in enumerate(legs)]
    if min(gaps)<1e-5: raise ValueError('Coincident leg directions')
    if kind=='T' and sorted(round(g,6) for g in gaps)!=[90,90,180]: raise ValueError('T requires perpendicular branch and straight through road')
    if kind=='X' and any(abs(g-90)>1e-6 for g in gaps): raise ValueError('X implementation supports perpendicular four-way only')
    if kind=='Y' and max(gaps)>=180-1e-6: raise ValueError('Y requires three sectors each <180 degrees')
    def end(l,side): return add(mul(l['u'],l['L']),mul(l['n'],side*l['h']))
    def chain(a,b,p,t,q,r,sa=1,sb=-1):
        for l,z in [(a,p),(b,t)]:
            d=dot(z,l['u'])
            if d < -EPS or d >= l['L']-EPS: raise ValueError(f"{l['id']}: fillet outside approach; engineering HOLD")
        return [line(end(a,sa),p),arc(p,t,q,r),line(t,end(b,sb))]
    edges=[]; centers=[]; radii=[]
    if kind=='BEND':
        if any(abs(g-90)<1e-6 for g in gaps) and abs(legs[0]['h']-legs[1]['h'])<EPS:
            i=min(range(n),key=lambda i:gaps[i]); a,b=legs[i],legs[(i+1)%n]; h=a['h']
            R=positive(spec.get('centerline_radius_mm'),'bend centreline radius')
            if R<=h: raise ValueError('Centreline radius must exceed half width')
            q=meet(a['n'],mul(b['n'],-1),R,R)
            p=mul(a['u'],dot(q,a['u'])); t=mul(b['u'],dot(q,b['u']))
            inner=chain(a,b,add(p,mul(a['n'],h)),add(t,mul(b['n'],-h)),q,R-h)
            outer=chain(b,a,add(t,mul(b['n'],h)),add(p,mul(a['n'],-h)),q,R+h)
            edges=[inner,outer] if i==0 else [outer,inner]
            centers=[line(mul(a['u'],a['L']),p),arc(p,t,q,R),line(t,mul(b['u'],b['L']))]
            check_chain(centers); radii=[R-h,R+h]
        else: raise ValueError('BEND implementation supports 90-degree equal-width roads only')
    else:
        for i,a in enumerate(legs):
            b=legs[(i+1)%n]; gap=gaps[i]; na=a['n']; nb=mul(b['n'],-1)
            if abs(gap-180)<1e-6:
                if abs(a['h']-b['h'])>EPS: raise ValueError('Unequal-width through road requires approved transition geometry')
                edges.append([line(end(a,1),end(b,-1))]); continue
            if gap>180: raise ValueError('Unsupported reflex sector')
            key=f"{a['id']}->{b['id']}"
            r=positive(spec.get('return_radii_mm',{}).get(key),'return radius '+key)
            q=meet(na,nb,a['h']+r,b['h']+r)
            p=sub(q,mul(na,r)); t=sub(q,mul(nb,r))
            edges.append(chain(a,b,p,t,q,r)); radii.append(r)
        centers=[line((0,0),mul(l['u'],l['L'])) for l in legs]
    ring=[]
    for c in edges:
        check_chain(c); ring.extend(sample(c))
    poly=Polygon(ring)
    if not poly.is_valid or poly.area<=0: raise ValueError('Overlapping/crossing junction edges or invalid footprint')
    for c in centers:
        if not poly.buffer(EPS).covers(LineString(points(c))): raise ValueError('Centreline outside road footprint')
    def translate(e):
        return {k:(add(v,node) if k in ('start','end','center') else v) for k,v in e.items()}
    return dict(kind=kind,units='mm',node_mm=node,edge_chains=[[translate(e) for e in c] for c in edges],centerlines=[translate(e) for e in centers],return_radii_mm=radii,interfaces=[dict(id=l['id'],left_mm=add(end(l,1),node),right_mm=add(end(l,-1),node),center_mm=add(mul(l['u'],l['L']),node),width_mm=2*l['h']) for l in legs],checks={'edge_chain_continuity':'PASS','line_arc_tangency':'PASS','sampled_footprint_topology':'PASS','sampled_centerline_containment':'PASS'},not_checked=['adjacent network interface matching','external facility collisions','vehicle swept path','approved design basis','plot-scale visual quality','engineering compliance'])

def emit(model,doc):
    m=doc.modelspace()
    for layer,items in [('ROAD_EDGE',[e for c in model['edge_chains'] for e in c]),('ROAD_CENTER',model['centerlines'])]:
        for e in items:
            if e['type']=='LINE': m.add_line(e['start'],e['end'],dxfattribs={'layer':layer})
            else:
                a=e['start_angle']; b=a+e['sweep']
                if e['sweep']<0: a,b=b,a
                m.add_arc(e['center'],e['radius'],a%360,b%360,dxfattribs={'layer':layer})

def new_doc():
    cfg=json.loads((ROOT/'references/CAD_STANDARD.json').read_text()); doc=ezdxf.new('R2013'); doc.units=4
    pat=cfg['linetype_patterns_paper_mm']['PP_CENTER']; doc.linetypes.new('PP_CENTER',dxfattribs={'description':'Plot plan center','pattern':[sum(abs(x) for x in pat),*pat]})
    for name in ['ROAD_EDGE','ROAD_CENTER']:
        s=cfg['layers'][name]; doc.layers.new(name,dxfattribs={'linetype':s['linetype'],'lineweight':s['lineweight_100th_mm'],'color':s['aci']})
    return doc

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('input',type=Path); p.add_argument('output',type=Path); a=p.parse_args()
    try:
        model=build(json.loads(a.input.read_text())); doc=new_doc(); emit(model,doc)
        audit=doc.audit()
        if audit.errors or audit.fixes: raise ValueError('DXF audit failed')
        doc.saveas(a.output); a.output.with_suffix('.json').write_text(json.dumps(model,indent=2)+'\n'); print('PASS: local geometry; engineering and network review NOT CHECKED')
    except (ValueError,KeyError,TypeError) as exc: p.exit(1,f'HOLD / FAIL: {exc}\n')
if __name__=='__main__': main()
