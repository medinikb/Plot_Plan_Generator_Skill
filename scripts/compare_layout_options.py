"""Candidate screening and comparison; not a layout generator or compliance validator."""
import argparse, csv, itertools, json, math
from pathlib import Path
from shapely.geometry import Polygon
from shapely.ops import unary_union

CHECKS=('scope_design_basis','verified_clearances','dyke_containment','road_geometry_and_dimensions','normal_gate_connectivity','emergency_access','vehicle_swept_path','rail_interfaces','drainage_and_environment','hazardous_zoning_and_licensing','maintenance_access','mandatory_reserve','external_interfaces','cad_and_plot_qa')
STATUSES={'PASS','FAIL','HOLD','NOT_CHECKED','NOT_APPLICABLE'}
NA_ALLOWED={'rail_interfaces','dyke_containment'}

def polygon(points):
    p=Polygon(points)
    if not p.is_valid or p.is_empty or p.area<=0 or not math.isfinite(p.area): raise ValueError('Invalid polygon')
    return p

def union(items):
    return unary_union([polygon(p) for p in items])

def evaluate(study):
    mode=study['land_mode']; assert mode in ('free','fixed','multi_parcel'), 'Unknown land mode'
    scope=study['required_facilities']; assert scope and all(float(a)>0 for a in scope.values()), 'Positive footprint areas required'
    fixed=union(study['fixed_land_polygons']) if mode=='fixed' else None
    rows=[]; fingerprints={}; ids=set()
    for c in study['candidates']:
        cid=c['id']; assert cid not in ids, 'Duplicate candidate ID'; ids.add(cid)
        land=union(c['land_polygons']); fac={k:polygon(v) for k,v in c['facility_polygons'].items()}; footprint=unary_union(list(fac.values())); dev=union(c['developed_polygons']); reserve=union(c.get('optional_reserve_polygons',[])); tol=1e-6
        failures=[]; holds=[]
        if set(fac)!=set(scope) or any(abs(fac[k].area-float(scope[k]))>tol for k in set(fac)&set(scope)): failures.append('inventory or footprint area differs from frozen basis')
        if fixed is not None and land.symmetric_difference(fixed).area>tol: failures.append('fixed legal parcel changed')
        if not land.covers(footprint) or not land.covers(dev) or not dev.covers(footprint): failures.append('land/developed envelope containment')
        if sum(p.area for p in fac.values())-footprint.area>tol: failures.append('facility footprint overlap')
        if not reserve.is_empty and (not land.covers(reserve) or reserve.intersection(dev).area>tol): failures.append('optional reserve outside land or overlaps developed envelope')
        for key in CHECKS:
            record=c.get('checks',{}).get(key,{}); status=record.get('status','NOT_CHECKED'); evidence=record.get('evidence','')
            if status not in STATUSES: raise ValueError(f'Invalid status: {status}')
            if status=='FAIL': failures.append(key)
            elif status in ('HOLD','NOT_CHECKED') or not str(evidence).strip() or (status=='NOT_APPLICABLE' and key not in NA_ALLOWED): holds.append(key)
        if study.get('basis_status')!='APPROVED': holds.append('design basis not approved')
        # Relative pairwise distances: rigid translations/rotations/reflections and boundary-only changes are not distinct.
        tags=sorted(fac); fp=tuple((a,b,round(fac[a].centroid.distance(fac[b].centroid),3)) for a,b in itertools.combinations(tags,2)); duplicate=fingerprints.get(fp); fingerprints.setdefault(fp,cid)
        if duplicate: failures.append('not materially distinct from '+duplicate)
        if len(tags)<2: holds.append('insufficient facility pairs to establish distinct arrangement')
        x,y,X,Y=land.bounds
        parts=list(reserve.geoms) if hasattr(reserve,'geoms') else [reserve]
        costs=c.get('lifecycle_cost'); cost=None
        if costs is not None:
            if not isinstance(costs.get('value'),(int,float)) or not math.isfinite(costs['value']) or costs['value']<0 or not costs.get('basis') or not costs.get('currency') or costs.get('approved') is not True: holds.append('lifecycle cost basis incomplete/unapproved')
            else: cost=costs['value']
        rows.append({'id':cid,'status':'FAIL' if failures else 'HOLD' if holds else 'SUBMITTED_CHECKS_PASS','failures':failures,'holds':holds,'land_m2':land.area,'land_acres':land.area/4046.8564224,'extent_m':[X-x,Y-y],'facility_footprint_m2':footprint.area,'developed_m2':dev.area,'footprint_utilization_pct':100*footprint.area/land.area,'developed_utilization_pct':100*dev.area/land.area,'land_objective_m2':dev.area if mode=='fixed' else land.area,'optional_reserve_m2':reserve.area,'largest_contiguous_optional_reserve_m2':max((p.area for p in parts),default=0),'lifecycle_cost':cost,'cost_basis':(costs.get('currency'),costs.get('basis')) if cost is not None else None,'duplicate_of':duplicate})
    eligible=[r for r in rows if r['status']=='SUBMITTED_CHECKS_PASS']; conditional=not eligible
    pool=eligible or [r for r in rows if r['status']=='HOLD']; comparable_cost=bool(pool) and all(r['lifecycle_cost'] is not None for r in pool) and len({r['cost_basis'] for r in pool})==1
    def objective(r):return (r['land_objective_m2'],-r['largest_contiguous_optional_reserve_m2'])+((r['lifecycle_cost'],) if comparable_cost else ())
    def dominates(a,b):return all(x<=y for x,y in zip(objective(a),objective(b))) and any(x<y for x,y in zip(objective(a),objective(b)))
    frontier=[r['id'] for r in pool if not any(dominates(s,r) for s in pool if s is not r)]
    A=min(pool,key=lambda r:(r['land_objective_m2'],r['id'])) if pool else None
    C=max(pool,key=lambda r:(r['largest_contiguous_optional_reserve_m2'],-r['land_objective_m2'])) if pool else None
    B=min(pool,key=lambda r:(r['lifecycle_cost'],r['id'])) if comparable_cost else None
    leaders={'A_min_land':A['id'] if A else None,'B_lowest_comparable_lifecycle_cost':B['id'] if B else None,'C_max_optional_reserve':C['id'] if C else None}
    return {'status':'CONDITIONAL_ONLY' if conditional else 'SUBMITTED_EVIDENCE_SCREENING_ONLY','candidate_count':len(rows),'eligible_count':len(eligible),'conditional_count':sum(r['status']=='HOLD' for r in rows),'failed_count':sum(r['status']=='FAIL' for r in rows),'pool_ids':[r['id'] for r in pool],'objective_leaders':leaders,'distinct_objective_leader_count':len(set(v for v in leaders.values() if v)),'pareto_ids':frontier,'comparable_cost':comparable_cost,'three_option_release':'NOT_VERIFIED - individual CAD deliverables and independent engineering review required','rows':rows,'limitations':['No automatic placement search, CAD export or independent authentication of submitted checks.','Areas and centroid-distance distinctness are screening proxies; verify full geometry and usable reserve access independently.','Objective leaders may coincide; agent must document three distinct alternatives or shortfall.','No global optimum claimed. Missing costs prevent economic ranking.']}

def main():
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--out',required=True);p.add_argument('--synthetic-demo',action='store_true',help='Non-engineering test fixtures only');p.add_argument('--engineering-models',type=Path,help='Directory containing candidate-ID/engineering_model.json');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);study=json.loads(Path(a.input).read_text())
    if not a.synthetic_demo:
        if not a.engineering_models:p.error('Real project comparison requires --engineering-models; use --synthetic-demo only for test fixtures')
        from oisd_review import write_report
        release=[]; models=[]
        for c in study['candidates']:
            cid=c['id']
            if Path(cid).name!=cid or cid in ('.','..'):raise ValueError('Unsafe candidate ID')
            path=a.engineering_models/cid/'engineering_model.json'
            if not path.exists():release.append({'id':cid,'status':'HOLD','reason':'Missing canonical engineering model'});continue
            model=json.loads(path.read_text())
            if model.get('id')!=cid:release.append({'id':cid,'status':'HOLD','reason':'Candidate identity mismatch'});continue
            models.append(model)
            r=write_report(model,out/cid);release.append({'id':cid,'status':r['status'],'eligible_for_optimization':r['eligible_for_optimization']})
        from terminal_siting import review_study
        (out/'engineering_release_status.json').write_text(json.dumps({'status':'NO_FEASIBLE_RELEASE','options':release,'study_siting':review_study(models)},indent=2));print('Engineering gate blocks ranking: unresolved or failed checks; no layout is approved for optimization.');return 2
    if a.engineering_models:p.error('Synthetic fixture mode cannot be combined with project engineering models')
    report=evaluate(study);report['synthetic_demo_only']=True;(out/'comparison.json').write_text(json.dumps(report,indent=2));rows=report['rows']
    if rows:
        with (out/'comparison.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
