#!/usr/bin/env python3
"""Controlled study preflight and private benchmark. Never auto-approve engineering."""
import argparse, csv, hashlib, itertools, json, math, subprocess, sys, os
from pathlib import Path
import ezdxf, fitz
from shapely.geometry import shape
from plot_compaction import physical, road_setbacks
from future_land import calculate
from oisd_review import write_report
from drafting_profile import audit as drafting_audit
from grid_profile import audit as grid_audit, pdf_audit
from adaptive_topology import road_graph

ROOT=Path(__file__).resolve().parent

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text())
def dump(p,x): Path(p).write_text(json.dumps(x,indent=2)+'\n')

def scope(m):
    # Dimensions are orientation-independent, not just equal footprint area.
    rows={}
    for f in m['facilities']:
        if f['category']=='boundary':continue
        g=physical(f); b=g.minimum_rotated_rectangle; cs=list(b.exterior.coords); dims=sorted(round(math.dist(cs[i],cs[i+1]),3) for i in range(2))
        if 'circle' in f:dims=[round(f['circle'][2],3)]
        rows[f['id']]={'category':f['category'],'service':f.get('service'),'dimensions_m':dims,'height_m':f.get('height_m'),'safe_capacity_kl':f.get('safe_capacity_kl'),'bay_count':len(f.get('bay_centres',[])),'provisional':bool(f.get('provisional_footprint'))}
    for f in m.get('ug_vessels',[]):rows[f['id']]={k:f.get(k) for k in ('service','diameter_m','length_m','capacity_m3')}
    return rows

def fingerprint(m):
    f={x['id']:physical(x).centroid for x in m['facilities'] if x['category']!='boundary'}
    return tuple(round(f[a].distance(f[b]),3) for a,b in itertools.combinations(sorted(f),2))

def one_file(d,suffix):
    found=list(d.glob('*'+suffix))
    if len(found)!=1:raise ValueError(f'{d}: expected exactly one {suffix}, found {len(found)}')
    return found[0]

def audit_option(d,m):
    errors=[]; x=one_file(d,'.dxf');p=one_file(d,'.pdf');doc=ezdxf.readfile(x); a=doc.audit();ms=doc.modelspace();
    layouts=[l for l in doc.layouts if l.name!='Model' and any(e.dxftype()!='VIEWPORT' for e in l)]
    if len(layouts)!=1:errors.append('Exactly one populated paper-space layout required')
    views=[v for l in layouts for v in l.query('VIEWPORT') if v.dxf.id!=1]
    if len(views)!=1:errors.append('Exactly one overall plan viewport required by this profile')
    scale=1/views[0].get_scale() if len(views)==1 else None
    if doc.units!=4:errors.append('Model must be mm at 1:1')
    if a.errors or a.fixes:errors.append('DXF database audit errors/fixes')
    dr=drafting_audit(doc,scale);errors+=dr['errors']
    if dr['potential_text_overlaps']:errors.append('Standalone text overlap')
    if not scale or grid_audit(doc,scale)['status']!='PASS':errors.append('Missing or invalid dotted DXF grid')
    if any(e.dxftype() in ('HATCH','SOLID','TRACE','MPOLYGON') for e in ms):errors.append('Model-space fill prohibited by owner outline-only policy')
    if len(ms.query('DIMENSION'))==0:errors.append('Missing native engineering dimensions')
    from collections import Counter
    tanks=Counter(round(float(f['circle'][2])*500,3) for f in m['facilities'] if f['category']=='tank' and 'circle' in f)
    shells=Counter(round(e.dxf.radius,3) for e in ms.query('CIRCLE') if e.dxf.layer.startswith('TANK_'))
    if any(shells[k]<v for k,v in tanks.items()):errors.append('Tank shell count or diameter mismatch in DXF')
    if not ms.query('ARC[layer=="ROAD_EDGE"]') and m.get('road_segments_m'):errors.append('Missing native road-edge arcs (supported junction network)')
    model_text=' '.join(e.dxf.text for e in ms.query('TEXT')).upper(); sheet_text=' '.join(e.dxf.text for l in layouts for e in l.query('TEXT')).upper()
    required=['DRAWING TITLE','DWG NO.','REFERENCE DRAWINGS','GENERAL NOTES','LEGEND','FACILITY REGISTER','ENGINEERING SCREENING','SELECTED DISTANCES']
    if m.get('dykes'):required+=['DYKE CAPACITY','PRODUCT TANKS']
    for word in required:
        if word not in sheet_text:errors.append('Missing paper-space panel: '+word)
    if m.get('terminal_siting') and not all(g in model_text for g in ['G-01','G-02','G-03']):errors.append('Missing gate labels')
    with fitz.open(p) as pdf:
        if len(pdf)!=1:errors.append('PDF is not single sheet')
        page=pdf[0]; size=sorted([page.rect.width*25.4/72,page.rect.height*25.4/72]); paper=next((k for k,v in {'A0':(841,1189),'A1':(594,841),'A2':(420,594),'A3':(297,420)}.items() if max(abs(a-b) for a,b in zip(size,v))<1.5),None)
        if paper is None:errors.append('Invalid physical paper size')
        layers={v['name'].lower() for v in pdf.get_ocgs().values()}
        if not {'grid','road_edge','plot_boundary','schedule','title_block'}<=layers:errors.append('PDF lacks required native layer export evidence')
    grid=pdf_audit(p)
    if grid['status']!='PASS':errors.append('Actual exported dotted grid check failed')
    return {'option':d.name,'drafting_status':'FAIL' if errors else 'AUTOMATED_CAD_SCREEN_PASS','errors':errors,'paper':paper,'scale':scale,'native_dimensions':dr['native_dimensions'],'road_arcs':len(ms.query('ARC[layer=="ROAD_EDGE"]')),'text_overlaps':len(dr['potential_text_overlaps']),'grid_marks':grid['marks'],'files':{'dxf':digest(x),'pdf':digest(p),'model':digest(d/'engineering_model.json')},'limitations':['Not a model-to-CAD full geometry reconciliation','Visual review, model-space dimension/line conflicts, AutoCAD and print verification remain required']}

def run_audit(root,basis,mode):
    root=Path(root); bp=read(basis); expected=bp['facility_scope']; fixed=bp.get('fixed_boundary_polygon'); expected_exclusions=bp.get('land_exclusion_polygons',[]); errors=[]; rows=[]; fingerprints=[]
    for o in 'ABC':
        d=root/o; m=read(d/'engineering_model.json'); local=[]
        if scope(m)!=expected:local.append('Frozen user inventory / dimensions / capacities mismatch')
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        b=physical(next(f for f in m['facilities'] if f['category']=='boundary'))
        if fixed is not None and b.symmetric_difference(Polygon(fixed)).area>1e-5:local.append('Fixed boundary changed')
        def excluded(raw):return unary_union([shape(p) if isinstance(p,dict) else Polygon(p) for p in raw])
        if excluded(expected_exclusions).symmetric_difference(excluded(m.get('land_exclusion_polygons',[]))).area>1e-5:local.append('Frozen project exclusion polygons changed')
        fp=fingerprint(m)
        if fp in fingerprints:local.append('Not materially different: centroid-distance fingerprint duplicates another option')
        fingerprints.append(fp)
        rr=calculate(m); r=write_report(m,d/'fresh_review'); setbacks=road_setbacks(m)
        stored=m.get('future_reserve_polygon');actual=rr['polygon'];
        if (stored is None)!=(actual is None) or (stored is not None and shape(stored).symmetric_difference(shape(actual)).area>1e-5):local.append('Future reserve is stale')
        qa=audit_option(d,m); local+=qa['errors']; errors.extend(o+': '+e for e in local)
        rows.append({**qa,'errors':local,'engineering_status':r['status'],'pair_holds':r['pair_counts'].get('HOLD',0),'gate_holds':r['gate_counts'].get('HOLD',0),'mapped_failures':sum(r[k].get(s,0) for k in ('gate_counts','pair_counts') for s in ('FAIL','CONDITIONAL_FAIL')),'land_m2':rr['land_m2'],'future_m2':rr['future_m2'],'future_pct':rr['future_pct'],'road_m2':shape(m['road_footprint']).intersection(b).area,'minimum_road_edge_m':min(v['actual_m'] for v in setbacks if v['actual_m'] is not None)})
    report={'mode':mode,'basis_sha256':digest(basis),'cad_status':'FAIL' if errors else 'AUTOMATED_CAD_SCREEN_PASS','engineering_release':'BLOCKED - independent approval and all engineering checks required','errors':errors,'options':rows}
    dump(root/'study_gate.json',report)
    keys=['option','drafting_status','engineering_status','mapped_failures','pair_holds','gate_holds','paper','scale','native_dimensions','road_arcs','grid_marks','land_m2','road_m2','future_m2','future_pct','minimum_road_edge_m']
    with (root/'comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(rows)
    print(json.dumps({k:v for k,v in report.items() if k!='options'},indent=2));return 2 if errors else 0

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('benchmark',help='Rebuild historical private benchmark ONLY');b.add_argument('--survey',type=Path,required=True);b.add_argument('--models',type=Path,required=True);b.add_argument('--out',type=Path,required=True)
    a=sub.add_parser('audit',help='Audit a completed current-project three-model CAD study, not generate placements');a.add_argument('--basis',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    if args.cmd=='audit':return run_audit(args.out,args.basis,'HISTORICAL_BENCHMARK_ONLY' if read(args.basis).get('benchmark_only') else 'PROJECT_DRAFT_AUDIT')
    if args.out.exists() and any(args.out.iterdir()):raise ValueError('Benchmark output must be empty')
    args.out.mkdir(parents=True,exist_ok=True)
    for o in 'ABC':
        d=args.out/o;d.mkdir();cmd=[sys.executable,str(args.models/'singimari_benchmark.py'),'--survey',str(args.survey),'--model',str(args.models/o/'engineering_model.json'),'--option',o,'--out',str(d)]
        with (d/'execution.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True,env={**os.environ,"PYTHONPATH":str(ROOT)+os.pathsep+os.environ.get("PYTHONPATH","")})
    return run_audit(args.out,args.models/'benchmark_basis.json','HISTORICAL_BENCHMARK_ONLY')
if __name__=='__main__':raise SystemExit(main())
