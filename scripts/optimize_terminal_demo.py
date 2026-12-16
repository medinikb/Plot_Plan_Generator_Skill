"""Numerically compact the nine-tank demonstration over three distinct road-cell layouts.
SLSQP continuous sizing + rounded metre candidates; actual CAD and OISD checks are mandatory.
This is not an arbitrary facility-placement solver or an engineering-feasibility release.
"""
import argparse,json,math,csv
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from compact_terminal_demo import build
from oisd_review import pair_rows, radius, geometry
from plot_compaction import battery_limits

INIT=np.array([15,200,200,150,150,115,130,130,150,150,15,15],float)
LOW=np.array([10,40,40,40,40,91.5,40,40,40,40,10,10],float)

def coords(p):
    xs=np.r_[p[0],p[0]+np.cumsum(p[1:5])];ys=np.r_[p[5],p[5]+np.cumsum(p[6:10])]
    return xs,ys,xs[-1]+p[10],ys[-1]+p[11]
def objective(p):
    _,_,w,h=coords(p);return w*h/1e5

def optimize(opt):
    m,xs,ys,_,_,cells=build(opt,params=INIT,geometry_only=True)
    from terminal_siting import review_siting
    rear=[r for r in review_siting(m) if r['id'].startswith('REAR-TANKAGE-')]
    if not rear or any(r['status']!='MEETS_NUMERIC' for r in rear):
        raise ValueError('V3.3 rear-tankage gate: inherited fixed-topology candidate cannot be optimized. Develop new rear-band geometry first. '+str(rear))
    base={f['id']:f for f in m['facilities']};blocks=battery_limits(m)
    for f in m['facilities']:
        if f.get('dyke') in cells:cells[f['id']]=cells[f['dyke']]
    allgeom={}
    for fid,f in base.items():
        if fid=='BOUNDARY':continue
        g=geometry(f);allgeom[fid]=np.array([q.bounds for q in g.geoms] if g.geom_type=='MultiPoint' else [g.bounds])
    pairs,_=pair_rows(m);terms=[];bounds_terms=[]
    for r in pairs:
        if r['required_m'] is None:continue
        a,b=r['from_id'],r['to_id'];lim=r['required_m']+.25
        if 'BOUNDARY' in (a,b):
            f=b if a=='BOUNDARY' else a;bounds_terms.append((f,lim+radius(base[f])));continue
        terms.append((a,b,lim+radius(base[a])+radius(base[b])))
    # All numerical physical separation checks are evaluated on exact point/axis-aligned rectangle primitives;
    # circles use analytic radii. Truck bay centres stay individual points.
    ids=list(allgeom);i_map={k:i for i,k in enumerate(ids)};rects=[];owners=[];indices={}
    for k,g in allgeom.items():
        indices[k]=list(range(len(rects),len(rects)+len(g)));rects.extend(g);owners.extend([i_map[k]]*len(g))
    rects=np.array(rects);owners=np.array(owners);ai=[];bi=[];req=[]
    for a,b,r in terms:
        for i in indices[a]:
            for j in indices[b]:ai.append(i);bi.append(j);req.append(r)
    ai,bi,req=np.array(ai),np.array(bi),np.array(req)
    # Additional clearance constraints for owner-defined battery limits to nearest road edge,
    # using 15.5 m as the search target, checked against actual filleted roads after generation.
    bterms=[]
    for k,g in blocks.items():
        if k in cells:
            i,j=cells[k];cx=(xs[i]+xs[i+1])/2;cy=(ys[j]+ys[j+1])/2;a,b,c,d=g.bounds
            bterms.append((i,j,max(cx-a,c-cx)+19.5,max(cy-b,d-cy)+19.5))
    bterms=np.array(bterms)
    def constraints(p):
        xx,yy,W,H=coords(p);delta=np.zeros((len(ids),4))
        for k,(i,j) in cells.items():
            if k not in i_map:continue
            dx=(xx[i]+xx[i+1]-xs[i]-xs[i+1])/2;dy=(yy[j]+yy[j+1]-ys[j]-ys[j+1])/2
            delta[i_map[k]]=(dx,dy,dx,dy)
        r=rects+delta[owners];a,b=r[ai],r[bi];dx=np.maximum(0,np.maximum(a[:,0]-b[:,2],b[:,0]-a[:,2]));dy=np.maximum(0,np.maximum(a[:,1]-b[:,3],b[:,1]-a[:,3]));z=list(np.hypot(dx,dy)-req)
        for k,lim in bounds_terms:
            t=r[indices[k]];z.append(min(np.min(t[:,0]),np.min(t[:,1]),W-np.max(t[:,2]),H-np.max(t[:,3]))-lim)
        for i,j,dx,dy in bterms:
            z.extend([p[1+int(i)]/2-dx,p[6+int(j)]/2-dy])
        z.extend([W-405.5,p[5]-91.5])
        return np.array(z)
    sol=minimize(objective,INIT,method='SLSQP',bounds=list(zip(LOW,[250]*12)),constraints=[{'type':'ineq','fun':constraints}],options={'maxiter':180,'ftol':1e-10})
    p=np.ceil(sol.x-1e-7);v=constraints(p)
    if v.min() < -1e-6:raise RuntimeError((opt,sol.message,float(v.min())))
    # Final integer coordinate descent from the rounded result; deterministic finite local search.
    tested=0
    for step in (5,2,1):
        improve=True
        while improve:
            improve=False
            for k in range(12):
                q=p.copy();q[k]-=step;tested+=1
                if q[k]>=LOW[k] and constraints(q).min()>=-1e-7:p=q;improve=True
    return p.astype(int).tolist(),dict(option=opt,solver_success=bool(sol.success),solver_message=sol.message,integer_candidates_tested=tested,minimum_screen_margin_m=float(constraints(p).min()),area_m2=round(objective(p)*1e5,3),parameters=p.astype(int).tolist())

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--render',action='store_true');a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    params={};logs=[]
    for o in 'ABC':
        p,log=optimize(o);params[o]=p;logs.append(log);print(log,flush=True)
    (a.out/'parameters.json').write_text(json.dumps(params,indent=2));(a.out/'search_log.json').write_text(json.dumps(logs,indent=2))
    results=[]
    for o,p in params.items():results.append(build(o,a.out/o,a.render,p))
    from terminal_siting import review_study
    siting=review_study([json.loads((a.out/o/'engineering_model.json').read_text()) for o in params])
    (a.out/'frontage_study_review.json').write_text(json.dumps(siting,indent=2))
    if siting['status']=='FAIL':raise RuntimeError(siting)
    (a.out/'comparison.json').write_text(json.dumps(results,indent=2))
    fields=['option','width_m','height_m','land_m2','road_area_m2','min_road_setback_m','reserve_m2','status','eligible_for_optimization']
    with (a.out/'comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(results)
if __name__=='__main__':main()
