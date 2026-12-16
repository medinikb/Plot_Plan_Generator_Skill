"""End-to-end artifact QA for the fixed terminal demo, not engineering approval."""
import sys,json,math,collections
from pathlib import Path
import ezdxf,fitz
p=Path(sys.argv[1]); d=ezdxf.readfile(p/'marketing_terminal_A0.dxf'); m=d.modelspace(); j=json.loads((p/'road_junction_geometry.json').read_text()); net=json.loads((p/'road_network_review.json').read_text()); a=json.loads((p/'access_review.json').read_text()); checks={}
def check(k,ok): checks[k]='PASS' if ok else 'FAIL'; assert ok,k
# Independently reconcile every emitted road primitive against the calculated junction geometry.
def pt(v): return tuple(round(float(x),3) for x in list(v)[:2])
def ln(a,b):return ('LINE',*sorted([pt(a),pt(b)]))
def ar(c,r,a,b):return ('ARC',pt(c),round(r,3),round(a%360,5)%360,round(b%360,5)%360)
for layer,items in [('ROAD_EDGE',[e for v in j.values() for c in v['edge_chains'] for e in c]),('ROAD_CENTER',[e for v in j.values() for e in v['centerlines']])]:
    ex=[]; obs=[]
    for e in items:
        if e['type']=='LINE':ex.append(ln(e['start'],e['end']))
        else:
            a0=e['start_angle']; b=a0+e['sweep']; ex.append(ar(e['center'],e['radius'],*( (a0,b) if e['sweep']>0 else (b,a0))))
    for e in m.query(f'*[layer=="{layer}"]'):
        if e.dxftype()=='LINE':obs.append(ln(e.dxf.start,e.dxf.end))
        elif e.dxftype()=='ARC':obs.append(ar(e.dxf.center,e.dxf.radius,e.dxf.start_angle,e.dxf.end_angle))
        else:obs.append(('UNEXPECTED',e.dxftype()))
    check(layer+'_exact_native_geometry',collections.Counter(ex)==collections.Counter(obs))
check('junction_graph_and_interfaces',net['status']=='PASS' and not net['mismatches'] and not net['dangling_ports'] and not net['unreachable'])
check('road_edge_endpoint_matching',net['native_edge_endpoint_matching']=='PASS')
check('registered_facility_footprints',net['facility_collision_status']=='PASS')
check('two_gate_geometry',a['normal_entry_count']==1 and a['normal_exit_count']==1 and a['gate_openings_match_road_crossings'])
r=[e.get_measurement() for e in m.query('DIMENSION') if e.dxf.dimtype&7==4]
from road_annotation import road_radius_dimensions
check('overall_road_radius_callouts_omitted',not road_radius_dimensions(d))
# Reopen native width dimensions and independently confirm their definition points on straight road edges.
from shapely.geometry import Point,LineString
widths=json.loads((p/'road_width_dimensions.json').read_text()); model=json.loads((p/'model.json').read_text())
edges=[LineString([tuple(e.dxf.start)[:2],tuple(e.dxf.end)[:2]]) for e in m.query('LINE[layer=="ROAD_EDGE"]')]
check('all_road_links_width_dimensioned',collections.Counter(tuple(sorted(x['link'])) for x in widths)==collections.Counter(tuple(sorted(x)) for x in model['road_links']) and len({x['dimension_handle'] for x in widths})==len(widths))
def valid_width(w):
    e=d.entitydb.get(w['dimension_handle'])
    if e is None or e.dxftype()!='DIMENSION' or abs(e.get_measurement()-w['width_m']*1000)>.001:return False
    pts=[tuple(e.dxf.defpoint2)[:2],tuple(e.dxf.defpoint3)[:2]]
    return {pt(v) for v in pts}=={pt([v*1000 for v in xy]) for xy in w['endpoints_m']} and all(min(l.distance(Point(v)) for l in edges)<.001 for v in pts)
check('native_width_dimensions_match_road_edges',all(valid_width(w) for w in widths))
check('grid_native_layer',d.layers.get('GRID').dxf.linetype=='PP_DOT' and d.layers.get('GRID').rgb==(160,160,160) and d.layers.get('GRID').dxf.lineweight==13)
vp=[e for e in d.layouts.get('A0-OVERALL-PLOT-PLAN').query('VIEWPORT') if e.dxf.id!=1];check('viewport_scale',len(vp)==1 and abs(vp[0].get_scale()-1/500)<1e-10)
with fitz.open(p/'marketing_terminal_A0.pdf') as pdf:
    page=pdf[0];check('a0_pdf_dimensions',abs(page.rect.width*25.4/72-1189)<1 and abs(page.rect.height*25.4/72-841)<1)
    marks=[(x,i) for x in page.get_drawings() if x.get('layer')=='grid' for i in x['items'] if i[0]=='l'];check('plotted_grey_dots',0.90*sum(e.dxf.start.distance(e.dxf.end)/1000 for e in m.query('LINE[layer=="GRID"]')) <= len(marks) <= 1.10*sum(e.dxf.start.distance(e.dxf.end)/1000 for e in m.query('LINE[layer=="GRID"]')) and all(abs(math.dist(i[1],i[2])-.2835)<.02 and max(abs(c-160/255) for c in x['color'])<.01 for x,i in marks))
check('dxf_database',not d.audit().errors)
result={'status':'PASS','checks':checks,'counts':{'junctions':len(j),'radius_dimensions':len(r),'road_width_dimensions':len(widths),'road_edge_arcs':net['edge_arc_count'],'road_center_arcs':net['center_arc_count'],'native_dimensions':len(m.query('DIMENSION')),'plotted_grid_marks':len(marks)},'engineering_status':'HOLD','limitations':['No AutoCAD opening or associativity verification','Sampled footprint QA; no vehicle swept-path or code compliance certification','Project-approved road design radii missing','Loading/parking access interfaces and rack crossing elevations HOLD']}
(p/'end_to_end_qa.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
