from grid_profile import apply as apply_grid_profile, prepare_export as prepare_grid_export, audit as audit_grid_profile, pdf_audit as audit_grid_pdf
from schedule_layout import schedule as native_schedule
from controlled_title_block import replace_demo_column
from drafting_profile import install as install_drafting, text_attrs, legacy_role, dimension_overrides, audit as drafting_audit
"""New illustrative candidate geometry for V3; uses unmodified shipped OISD and road engines."""
import sys, math, json, csv, argparse, itertools
from pathlib import Path
import ezdxf
from ezdxf.enums import TextEntityAlignment
from ezdxf.addons.drawing import Frontend,RenderContext,config,layout,pymupdf
from ezdxf.addons.drawing.pipeline import RenderPipeline2d
from ezdxf.math import BoundingBox2d
from shapely.geometry import Polygon,Point,LineString,box,mapping
from shapely.ops import unary_union
from road_network_integrated import build_network
import road_junction as junction
from oisd_review import write_report,dyke_volume,minimum_flat_dyke_area, pair_rows
from plot_compaction import select_scale, road_setbacks, residual_candidates, battery_limits
from sheet_template import build as sheet
ROOT=Path(__file__).resolve().parents[1]
BASE=json.loads((ROOT/'examples/oisd_engineering_demo_B.json').read_text())
BASEF={f['id']:f for f in BASE['facilities']}
PALETTE=json.loads((ROOT/'references/colour_palette.json').read_text())

def build(option,out=None,render=False,params=None,geometry_only=False,*,sheet_mode="AUTO",sheet_orientation="AUTO",single_sheet=True):
    if out is not None: out.mkdir(parents=True,exist_ok=True)
    # Independent width distribution per band. Local rear loops are not forced
    # to inherit the largest dyke height. Params: widths (four rows), heights,
    # and optional two-row upper layout for the single-rail option.
    from adaptive_topology import cell_edges, build_adaptive_network, side_clearance_report
    from collections import defaultdict
    rw=params['rows'];heights=params['heights'];two=params.get('two_upper',False)
    W=params.get('width',30+max(sum(r) for r in rw));operating=30+sum(heights);H=params.get("plot_height_m",operating);R=H-operating
    if R<0:raise ValueError("Supplied plot height insufficient; redesign without changing scope")
    offsets=params.get('offsets',[15.]*len(rw))
    assert len(offsets)==len(rw) and all(o>=15 and o+sum(row)<=W-15+1e-6 for o,row in zip(offsets,rw))
    xsrows=[]
    for o,row in zip(offsets,rw):
        xx=[float(o)]
        for v in row:xx.append(xx[-1]+v)
        xsrows.append(xx)
    ys=[R+15.]
    for v in heights:ys.append(ys[-1]+v)
    reserve=box(0,0,W,R);boundary=box(0,0,W,H)
    # Separate width/height for each dyke cell, sharing the rear collector.
    positions={'A':{'MS':(0,0),'HSD':(1,0),'ETH':(2,0),'BD':(3,0)},'B':{'MS':(0,0),'HSD':(1,0),'ETH':(3,0),'BD':(2,0)},'C':{'MS':(1,0),'HSD':(0,0),'ETH':(2,0),'BD':(3,0)}}[option]
    dh={'MS':44,'HSD':80,'ETH':28,'BD':28}
    local_depths={i: (dh[p]+39 if params.get('local_loops',True) else heights[0]) for p,(i,j) in positions.items()}
    # Add 5 m to short cell at MS interface if adjacent T-junctions would be <20 m apart.
    for i in range(3):
        if 0<abs(local_depths[i]-local_depths[i+1])<27:
            small=min(i,i+1,key=lambda k:local_depths[k]);large=max(i,i+1,key=lambda k:local_depths[k]);local_depths[large]=local_depths[small]+27
    for i in local_depths:
        if heights[0]-local_depths[i]<24:local_depths[i]=heights[0]
    assert max(local_depths.values())<=heights[0]
    seg=[];rr=xsrows[0]
    for i in range(4):seg+=cell_edges(rr[i],ys[0],rr[i+1],ys[0]+local_depths[i])
    # Two edge connectors link the tankage collector to the rail access ring.
    for i,x in [(0,rr[0]),(3,rr[-1])]:
        if i not in params.get("rear_connectors",[0,3]):continue
        if ys[0]+local_depths[i]<ys[1]:seg.append(((x,ys[0]+local_depths[i]),(x,ys[1])))
    seg+=cell_edges(15,ys[1],W-15,ys[2])
    for j in range(2,len(heights)):
        xx=xsrows[j-1]
        for i in range(len(xx)-1):seg+=cell_edges(xx[i],ys[j],xx[i+1],ys[j+1])
    last=xsrows[-1];gx=[last[1],last[-2]]
    seg += [((x,ys[-1]),(x,H+10)) for x in gx]
    gates=[dict(id=f'G-0{i+1}',role=r,width_m=8,opening_m=[(x-4,H),(x+4,H)]) for i,(r,x) in enumerate(zip(['ENTRY','EXIT'],gx))]
    # Separate west-side emergency gate on the logistics collector, outside rear reserve.
    ey=ys[1]
    seg.append(((-10,ey),(15,ey)))
    gates.append(dict(id='G-03',role='EMERGENCY_EXIT',width_m=8,opening_m=[(0,ey-4),(0,ey+4)]))
    if not geometry_only:
        nodes,links,models,road,paths,spec,qa=build_adaptive_network(seg)
        openings=unary_union([LineString(g['opening_m']) for g in gates]);assert openings.symmetric_difference(boundary.boundary.intersection(road)).length<1e-6
    def cell(i,j):
        xx=xsrows[0 if j==0 else j-1]
        return ((xx[i]+xx[i+1])/2,ys[0]+local_depths[i]/2 if j==0 else (ys[j]+ys[j+1])/2)
    fac=[]; dy=[]; fw=[]; fgeom={}; dgeom={}; cell_ids={}; dyke_cells={}
    def register(fid,shape,**kw):
        f={**BASEF[fid],**kw}; f.pop('polygon',None);f.pop('circle',None)
        if isinstance(shape,tuple):f['circle']=list(shape); g=Point(shape[:2]).buffer(shape[2]/2,quad_segs=64)
        else:f['polygon']=list(shape.exterior.coords);g=shape
        fac.append(f);fgeom[fid]=g;return f
    def building(fid,i,j):
        g=Polygon(BASEF[fid]['polygon']);w,h=g.bounds[2]-g.bounds[0],g.bounds[3]-g.bounds[1];x,y=cell(i,j);g=box(x-w/2,y-h/2,x+w/2,y+h/2)
        f=register(fid,g); cell_ids[fid]=(i,j)
        if fid=='TLG-01':f['bay_centres']=[[x-w/2+9.75+k*9.2,y-h/2+10] for k in range(8)]
        # Admin, warehouse actual functions unknown; screen as hypothetical service classification (not approved).
        if fid in ('AD-01','WH-01'):f['minimal_manning_no_hot_work']=True
        return f

    for product,(i,j) in positions.items():
        x,y=cell(i,j);tag='DYKE-'+product;dyke_cells[tag]=(i,j)
        dims={'MS':(116,44),'HSD':(82,80),'ETH':(28,28),'BD':(28,28)};w,h=dims[product]
        # Tank center offsets copied from prior geometry, centered within enclosure.
        offsets={'MS':[(-38,0),(0,0),(38,0)],'HSD':[(-20,-20),(20,-20),(-20,20),(20,20)],'ETH':[(0,0)],'BD':[(0,0)]}[product]
        diameter={'MS':24,'HSD':26,'ETH':12,'BD':12}[product];height=12 if product in ('MS','HSD') else 8
        for k,(dx,dy0) in enumerate(offsets,1):
            cap=math.pi*(diameter/2)**2*height
            register(f'{product}-{k:02}',(x+dx,y+dy0,diameter),height_m=height,complete_contents_kl=cap,safe_capacity_kl=.9*cap,roof_group='floating' if product=='MS' else 'fixed',petroleum_class={'MS':'A','HSD':'B','ETH':'A','BD':'C'}[product],classification_confirmed=False,dyke=tag)
        outer=box(x-w/2,y-h/2,x+w/2,y+h/2);inner=outer.buffer(-.65,join_style=2);dgeom[tag]=outer
        dl,dc=(200,250) if product in ('MS','HSD') else (30,40)
        dy.append(dict(id=tag,polygon=list(outer.exterior.coords),inside_toe_polygon=list(inner.exterior.coords),inside_area_m2=inner.area,wall_height_m=1.8,liquid_depth_m=1.5,other_displacement_liquid_m3=dl,other_displacement_crest_m3=dc,geometry_basis='vertical_walls_flat_floor',inputs_approved=False))
    # each listed building occupies independent road cell; FW compound only grouped.
    places={'TLG-01':(0,2),'PH-01':(1,2),'PARKING':(2,2),'WH-01':(3,2),'ETP-01':(2,3),'SS-01':(3,3),'UT-01':(3,4),'AD-01':(0,4),'CR-01':(0,3),'FS-01':(1,4)}
    fw_cell=(2,4)
    if option=='B':places.update({'ETP-01':(3,3),'SS-01':(2,3),'PH-01':(2,2),'PARKING':(1,2),'AD-01':(1,4),'FS-01':(0,4),'CR-01':(0,3),'UT-01':(2,4)});fw_cell=(3,4)
    if option=='C':places.update({'TLG-01':(1,2),'PH-01':(0,2),'ETP-01':(1,3),'SS-01':(0,3),'UT-01':(1,4),'AD-01':(2,4),'CR-01':(3,3),'FS-01':(3,4)});fw_cell=(0,4)
    if params.get('compact_service_row') and option in ('B','C'):
        # No empty through-cell for the support band. These remain distinct
        # independently bounded functions, but the row can be shorter.
        order=['CR-01','SS-01','ETP-01'] if option=='B' else ['SS-01','ETP-01','CR-01']
        places.update({fid:(i,3) for i,fid in enumerate(order)})
    if two:
        assert option=='A'
        places={'CR-01':(0,2),'TLG-01':(1,2),'PH-01':(2,2),'PARKING':(3,2),'WH-01':(4,2),'ETP-01':(5,2),'SS-01':(6,2),'AD-01':(0,3),'FS-01':(1,3),'UT-01':(3,3)};fw_cell=(2,3)
    for fid,(i,j) in places.items():
        if fid=='UT-01':
            g=Polygon(BASEF[fid]['polygon']);w,h=g.bounds[2]-g.bounds[0],g.bounds[3]-g.bounds[1];x,y=cell(i,j);register(fid,box(x-w/2,y+12-h/2,x+w/2,y+12+h/2));cell_ids[fid]=(i,j)
            # Explicit hypothetical raw-water tank; no actual water balance or capacity approval.
            BASEF['RW-01']={'id':'RW-01','category':'utility','category_confirmed':False,'utility_role':'raw_water_tank','service':'RAW WATER'}
            register('RW-01',(x,y-15,16));cell_ids['RW-01']=(i,j)
        else:building(fid,i,j)
    for fid in ('FW-01','FW-02','FWPH'): cell_ids[fid]=fw_cell
    x,y=cell(*fw_cell); register('FW-01',(x-22,y+17,16));register('FW-02',(x+1,y+17,16));register('FWPH',box(x-14,y-25,x+9,y-6))
    policy=dict(frontage_segment_m=[[0,H],[W,H]],frontage_depth_m=125,max_gate_distance_m=250,control_behind_admin_required=(option=='A'),basis='Illustrative owner planning screen, not OISD distances')
    nsp=1 if option=='A' else 2; wagons=50//nsp; pitch=14.; allow=10.; length=wagons*pitch+2*allow
    railx=W/2; raily=(ys[1]+ys[2])/2
    spurs=[]
    for i in range(nsp):
        y=raily-10 if nsp==1 else raily+(-10 if i==0 else 10)
        fid=f'RAIL-{i+1}';x0=railx-length/2;x1=railx+length/2
        register(fid,box(x0,y-2,x1,y+2),rail_role='loading')
        spurs.append(dict(facility_id=fid,assigned_wagons=wagons,end_clearances_m=[allow,allow],alignment_m=[[x0,y],[x1,y]],loading_segment_m=[[x0,y],[x1,y]]))
    register('RLG-01',box(railx-length/2,raily-6,railx+length/2,raily+6))
    register('BOUNDARY',boundary)
    rail_plan=dict(required_wagons=50,wagon_pitch_m=pitch,loading_spurs=spurs)
    common=dict(id=option,basis=dict(approved=False,receipt_mode=None,control_room_blast_resistant=None),facilities=fac,dykes=dy,terminal_siting=policy,gates=gates,rail_plan=rail_plan,future_reserve_polygon=None)
    if geometry_only:
        return common,xsrows,ys,W,H,{**cell_ids,**dyke_cells}
    physical={**{k:v for k,v in fgeom.items() if k!='BOUNDARY'},**dgeom}
    overlaps=[(k,round(road.intersection(v).area,6)) for k,v in physical.items() if road.intersection(v).area>1e-5];assert not overlaps,overlaps
    assert all(boundary.covers(v) for v in physical.values())
    # Tank vs its own dyke is intentional; all other physical polygons must not overlap.
    for (ka,a),(kb,b) in itertools.combinations(physical.items(),2):
        if any(f['id']==ka and f.get('dyke')==kb or f['id']==kb and f.get('dyke')==ka for f in fac):continue
        assert a.intersection(b).area<1e-5,(ka,kb)
    m=dict(**common,road_footprint=mapping(road),road_width_m=8,assumptions='Illustrative only: product class A/B/A/C, tank height 12/8 m, safe capacity 90% geometric contents, flat vertical wall dykes, assumed obstruction volumes and design depth; no approved inputs. Rail tie-in not designed.')
    setback=road_setbacks(m,15);assert all(x['status']=='MEETS_NUMERIC' for x in setback),[(x['id'],x['actual_m']) for x in setback if x['status']!='MEETS_NUMERIC']
    from future_land import apply as apply_future
    land_report=apply_future(m);reserves=land_report['parts'];reserve=Polygon() if not land_report['polygon'] else __import__('shapely.geometry',fromlist=['shape']).shape(land_report['polygon']);m['road_topology']={'nodes_m':nodes,'links':links,'junction_counts':qa['junction_counts'],'policy':'adaptive orthogonal local loops'};m['owner_road_setback_m']=15;m['future_candidates']=reserves;m['boundary_mode']='free';m['battery_limits_approved']=False;m['battery_limit_basis']='Illustrative outer dyke and standalone facility footprint proxy; road footprint used as berm edge proxy pending survey/design confirmation.'
    side_rows=side_clearance_report(m)
    assert not any(v['dyke_side_required'] and v['status'] in ('FAIL','HOLD') for v in side_rows), 'Missing or inadequate facing dyke road'
    (out/'side_clearance_review.json').write_text(json.dumps(side_rows,indent=2))
    (out/'optimization_hold.json').write_text(json.dumps({'status':'HOLD','reason':'Review remaining excess gaps; approve actual battery limits, road berms and access before feasibility ranking','review_trigger_m':20.5,'excess_rows':[v for v in side_rows if v['status']=='REVIEW_EXCESS']},indent=2))
    (out/'road_setback_review.json').write_text(json.dumps(setback,indent=2));(out/'future_candidates.json').write_text(json.dumps(reserves,indent=2))
    (out/'engineering_model.json').write_text(json.dumps(m,indent=2));r=write_report(m,out)
    assert not any(r['pair_counts'].get(k,0) or r['gate_counts'].get(k,0) for k in ('FAIL','CONDITIONAL_FAIL')), 'Candidate rejected; inspect oisd_review.json including ROAD-SHARED-CORRIDOR'
    ds=[]
    for d in dy:
        tanks=[f for f in fac if f.get('dyke')==d['id']];v=dyke_volume(d,tanks);ds.append(dict(dyke=d['id'],inside_area_m2=d['inside_area_m2'],**v))
    (out/'dyke_review.json').write_text(json.dumps(ds,indent=2)); print(option,W,H,r['pair_counts'],r['gate_counts'],flush=True)
    for f in r['pairs']:
        if f['status'] in ('FAIL','CONDITIONAL_FAIL'):print(f['from_id'],f['to_id'],f['actual_m'],f['required_m'],flush=True)
    for f in r['gates']:
        if f['status']=='FAIL':print('GATE',f['id'],f['reason'],flush=True)
    data=dict(option=option,road_junction_counts=qa['junction_counts'],side_clearance_excess_m=sum(max(0,(v['actual_m'] or 15)-15) for v in side_clearance_report(m)),rail_spurs=nsp,wagons_per_spur=wagons,loading_length_m=length,reserve_pct=100*reserve.area/boundary.area,width_m=W,height_m=H,land_m2=W*H,road_area_m2=road.intersection(boundary).area,road_edge_arc_count=qa['edge_arc_count'],reserve_m2=sum(v['area_m2'] for v in reserves),min_road_setback_m=min(v['actual_m'] for v in setback),pair_counts=r['pair_counts'],gate_counts=r['gate_counts'],status=r['status'],eligible_for_optimization=r['eligible_for_optimization'])
    (out/'summary.json').write_text(json.dumps(data,indent=2));(out/'road_qa.json').write_text(json.dumps(qa,indent=2));
    if not render:return data
    # Generate CAD from SAME canonical geometry, retaining native tangent line and arc entities.
    scale=select_scale(W,H); doc=sheet(scale);doc.units=4;P=doc.layouts.get('A0_SMT_PROFILE');M=doc.modelspace();doc.layouts.set_active_layout(P.name)
    for e in list(P):
        if e.dxf.layer not in ('DRAWING_BORDER','SHEET_ZONE') and not(e.dxftype()=='VIEWPORT' and e.dxf.id==1):P.delete_entity(e)
    for l,(hexcol,_) in PALETTE.items():
        if l not in doc.layers:doc.layers.new(l,dxfattribs={'color':7,'lineweight':35})
        lyr=doc.layers.get(l);lyr.rgb=tuple(bytes.fromhex(hexcol[1:]));lyr.dxf.lineweight=70 if l in ('PLOT_BOUNDARY','BOUNDARY_WALL') else 50 if l.startswith('TANK_') or l in ('DYKE_WALL','ROAD_EDGE') else 13 if l=='GRID' else 35
    install_drafting(doc)
    q=lambda p:(p[0]*1000,p[1]*1000)
    def ln(a,b,l):return M.add_line(q(a),q(b),dxfattribs={'layer':l,'ltscale':1})
    def poly(g,l):M.add_lwpolyline([q(p) for p in g.exterior.coords[:-1]],close=True,dxfattribs={'layer':l})
    def txt(s,x,y,h=2.4,layer='TEXT',rot=0):e=M.add_text(s,dxfattribs={**text_attrs(legacy_role(h,layer,True),scale),'layer':layer,'rotation':rot});e.set_placement(q((x,y)),align=TextEntityAlignment.MIDDLE_CENTER)
    def pt(s,x,y,h=3.0):P.add_text(s,dxfattribs={**text_attrs(legacy_role(h)),'layer':'SHEET_NOTE'}).set_placement((x,y))
    def pl(a,b,l='TITLE_BLOCK'):P.add_line(a,b,dxfattribs={'layer':l})
    def pr(x,y,w,h):P.add_lwpolyline([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],close=True,dxfattribs={'layer':'TITLE_BLOCK'})
    ov={'dimlfac':.001,'dimtxt':2.2*scale,'dimasz':1.6*scale,'dimexo':.6*scale,'dimexe':.8*scale,'dimgap':.6*scale,'dimdec':1,'dimzin':8,'dimpost':'<> m','dimclrd':7,'dimclre':7,'dimclrt':7,'dimtad':1,'dimscale':1}
    ov.update(dimension_overrides(doc,scale))
    def dim(a,b,base,angle=0):o=M.add_linear_dim(base=q(base),p1=q(a),p2=q(b),angle=angle,override=ov,dxfattribs={'layer':'DIMENSION'});o.render()
    def dia(x,y,d):o=M.add_diameter_dim(center=q((x,y)),radius=d*500,angle=-40,override=ov,dxfattribs={'layer':'DIMENSION'});o.render()
    for x in range(0,int(W)+1,50):ln((x,-5),(x,H+5),'GRID');txt('E '+str(x),x,H+7,1.8,'GRID_LABEL')
    for y in range(0,int(H)+1,50):ln((-5,y),(W+5,y),'GRID');txt('N '+str(y),-7,y,1.8,'GRID_LABEL',90)
    poly(boundary,'PLOT_BOUNDARY');remaining=boundary.boundary.difference(road)
    for part in remaining.geoms if hasattr(remaining,'geoms') else [remaining]:M.add_lwpolyline([q(p) for p in part.coords],dxfattribs={'layer':'BOUNDARY_WALL'})
    for jmodel in models.values():junction.emit(jmodel,doc)
    for a,b in links:
        x1,y1=nodes[a];x2,y2=nodes[b];x=(x1+x2)/2;y=(y1+y2)/2
        # Gate approach dimensions at actual boundary, away from junction return.
        if max(y1,y2)>H:y=H+3
        if x1==x2:dim((x-4,y),(x+4,y),(x,y+3),0)
        else:dim((x,y-4),(x,y+4),(x+3,y),90)
    # Overall plot plan: no road-radius callouts; geometry remains unchanged.
    for g in gates:
        if g['role']=='EMERGENCY_EXIT':
            y=(g['opening_m'][0][1]+g['opening_m'][1][1])/2
            txt('G-03 EMERGENCY EXIT',35,y+9,2.3);ln((9,y),(-7,y),'FLOW_ARROW');ln((-7,y),(-3,y+2),'FLOW_ARROW');ln((-7,y),(-3,y-2),'FLOW_ARROW');continue
        x=g['opening_m'][0][0]+4;role=g['role'];txt(role,x+10,H+16,2.3);s,t=(H+10,H-8) if role=='ENTRY' else (H-8,H+10);ln((x,s),(x,t),'FLOW_ARROW');sgn=1 if t>s else -1
        ln((x,t),(x+2,t-sgn*4),'FLOW_ARROW');ln((x,t),(x-2,t-sgn*4),'FLOW_ARROW')
    for d in dy:
        outer=Polygon(d['polygon']);inner=Polygon(d['inside_toe_polygon']);poly(outer,'DYKE_WALL');poly(inner,'DYKE_WALL');x1,y1,x2,y2=outer.bounds
        txt(d['id'],(x1+x2)/2,y2+4.5,2.2);dim((x1,y1),(x2,y1),(x1,y1-3),0);dim((x1,y1),(x1,y2),(x1-3,y1),90)
        # Mark indicative firewall divisions only; heights and containment details remain on HOLD.
        if d['id']=='DYKE-MS':
            for x in ((x1+x2)/2-19,(x1+x2)/2+19):ln((x,y1+.65),(x,y2-.65),'DYKE_WALL')
        if d['id']=='DYKE-HSD':
            x=(x1+x2)/2;y=(y1+y2)/2;ln((x,y1+.65),(x,y2-.65),'DYKE_WALL');ln((x1+.65,y),(x2-.65,y),'DYKE_WALL')
    for f in fac:
        fid=f['id'];c=f['category'];
        if c=='boundary':continue
        if 'circle' in f:
            x,y,d=f['circle'];l='FIREWATER' if c=='fw_tank' else 'UTILITY_BLOCK' if fid=='RW-01' else 'TANK_'+f['service'].upper();M.add_circle(q((x,y)),d*500,dxfattribs={'layer':l});M.add_circle(q((x,y)),(d/2-.35)*1000,dxfattribs={'layer':'EQUIPMENT'});ln((x-d/2-1,y),(x+d/2+1,y),'EQUIPMENT_CENTER');ln((x,y-d/2-1),(x,y+d/2+1),'EQUIPMENT_CENTER');txt(fid,x,y+3.0,2.3);dia(x,y,d);continue
        g=fgeom[fid];x1,y1,x2,y2=g.bounds;x,y=g.centroid.coords[0];l={'truck':'ROAD_GANTRY','wagon':'RAIL_GANTRY','rail_stabling':'RAIL','product_pump':'PUMP_HOUSE','fw_pump':'FIREWATER','utility':'UTILITY_BLOCK','etp':'UTILITY_BLOCK','substation':'UTILITY_BLOCK'}.get(c,'BUILDING');
        if c=='rail_stabling':
            for yy in (y-0.75,y+.75):ln((x1,yy),(x2,yy),'RAIL')
            for xx in range(int(x1),int(x2),5):ln((xx,y-1.4),(xx,y+1.4),'RAIL_SLEEPER')
            
            for k in range(wagons):
                xx=x1+allow+k*pitch;poly(box(xx+.5,y-1.6,xx+pitch-.5,y+1.6),'RAIL')
            txt(f'{fid} / {wagons} WAGONS / {length:.0f} m',x+(-length*.30 if fid=='RAIL-1' else length*.30),raily,2.3);dim((x1,y),(x2,y),(x1,y-7),0);continue
        poly(g,l);poly(g.buffer(-.6,join_style=2),'EQUIPMENT');labels={'AD-01':'ADMIN','CR-01':'CONTROL ROOM','FS-01':'FIRE STATION','SS-01':'SUBSTATION','PH-01':'PRODUCT PUMP','FWPH':'FW PUMP HOUSE','UT-01':'UTILITY','ETP-01':'ETP / OWS','WH-01':'WAREHOUSE','TLG-01':'TRUCK GANTRY','RLG-01':'RAIL PLATFORM','PARKING':'TRUCK PARKING'}
        
        if c=='wagon':txt('LOADING PLATFORM',x,y,2.2)
        elif fid in ('FWPH','PH-01','PARKING','ETP-01','SS-01','FS-01','CR-01'):
            txt(labels[fid],x,y2+4.5,2.2);txt(fid,x,y+3 if fid in ('FWPH','PH-01','PARKING') else y,1.9)
        else:
            txt(labels[fid],x,y+(10 if c=='truck' else 2.6),2.2);txt(fid,x,y-2.6,1.9) if c!='truck' else None
        if c=='truck':
            for k,(xx,yy) in enumerate(f['bay_centres']):poly(box(xx-3.5,yy-6,xx+3.5,yy+6),'EQUIPMENT');txt(str(k+1),xx,yy,1.6)
        if fid=='PARKING':
            for xx in range(int(x1+4),int(x2-4),6):poly(box(xx,y1+2,xx+4.5,y2-2),'EQUIPMENT')
        if fid in ('FWPH','PH-01'):
            for xx in (x-6,x,x+6):M.add_circle(q((xx,y-5)),1800,dxfattribs={'layer':'EQUIPMENT'})
        dim((x1,y1),(x2,y1),(x1,y1-3),0);dim((x1,y1),(x1,y2),(x1-3,y1),90)
    from shapely.geometry import shape
    for v in reserves:
        g=shape(v['polygon']);poly(g,'FUTURE');x,y=g.representative_point().coords[0];txt(f'FUTURE DEVELOPMENT - {100*reserve.area/boundary.area:.2f}% OF TOTAL LAND',x,y,2.2);
        if R>0:dim((0,0),(0,R),(-14,0),90)
    # Native aligned dimensions for each nearest battery-limit/road pair, including oblique locations.
    for row in setback:
        a,b=row['battery_point'],row['road_point'];dist=row['actual_m'];dx,dy0=b[0]-a[0],b[1]-a[1];off=2.5
        base=((a[0]+b[0])/2-dy0/dist*off,(a[1]+b[1])/2+dx/dist*off);dim(a,b,base,math.degrees(math.atan2(dy0,dx)))
    dim((0,0),(W,0),(0,-10),0);dim((0,0),(0,H),(-14,0),90)
    # A0 layout: 920x650 mm model viewport, right-hand review/legend, bottom table.
    P.add_viewport(center=(470,470),size=(900,650),view_center_point=q((W/2,H/2)),view_height=650*scale,dxfattribs={'layer':'VIEWPORT','flags':16384});pt(f'OPTION {option} | MARKETING TERMINAL | V4.3',30,813,7.0);pt('DIAGNOSTIC CONCEPT - NOT APPROVED / NOT FOR CONSTRUCTION',30,804,3.5)
    pt('N (ASSUMED)',870,793,3.3);
    # Actual viewport scale bar, 0-100 m, line-only
    barlen=100000/scale;pl((32,787),(32+barlen,787));
    for j in range(5):
        xx=32+j*barlen/4;pl((xx,785),(xx,789));pt(str(j*25),xx-2,791,2.5)
    pt('m',36+barlen,791,2.5);
    pl((882,774),(882,790),'NORTH_SYMBOL');pl((882,790),(879,785),'NORTH_SYMBOL');pl((882,790),(885,785),'NORTH_SYMBOL')
    X=940;PW=232
    def section(y,h,title,lines,step=8):
        pr(X,y,PW,h);pt(title,X+5,y+h-8,4);pl((X,y+h-12),(X+PW,y+h-12));
        for k,s in enumerate(lines):pt(s,X+5,y+h-21-step*k,3.0)
    counts=r['pair_counts'];gc=r['gate_counts'];section(663,150,'ENGINEERING SCREENING',[f'Release status: {r["status"]}',f'All {r["pair_count"]} registered pairs screened',f'Numeric meets: {counts.get("MEETS_NUMERIC",0)}',f'Conditional meets: {counts.get("CONDITIONAL_MEETS",0)}',f'Mapped shortfalls: {counts.get("FAIL",0)+counts.get("CONDITIONAL_FAIL",0)}',f'Unresolved pairs: {counts.get("HOLD",0)}',f'Engineering gate failures: {gc.get("FAIL",0)}',f'Engineering gate holds: {gc.get("HOLD",0)}','Numerical compaction only; approval HOLD.', 'Full rule sources / margins: separate CSV.'])
    section(537,126,'ASSUMPTIONS / HOLDS',['Tank sizes retained; heights 12 m / 8 m assumed.','Class A / B / A / C hypothetical; SDS required.','Flat floor, vertical walls, H=1.8 m, h=1.5 m.','Displacement allowances illustrative only.','15 m road setback; emergency external access HOLD.','Wind rose, grading, firewater, hazardous zones HOLD.',f'{nsp} rail spur(s), {wagons} wagons each, 14 m pitch assumed.','Controlled current standards / review mandatory.'])
    pr(X,361,PW,176);pt('BOUNDARY COLOUR LEGEND',X+5,529,4)
    legend=[('PLOT_BOUNDARY','Land / boundary wall'),('ROAD_EDGE','Road edge'),('TANK_MS','MS tank'),('TANK_HSD','HSD tank'),('TANK_ETHANOL','Ethanol tank'),('TANK_BIODIESEL','Biodiesel tank'),('DYKE_WALL','Dyke wall / indicative firewall'),('PUMP_HOUSE','Product pump'),('FIREWATER','Firewater'),('UTILITY_BLOCK','Utilities / ETP / electrical'),('BUILDING','Buildings / parking'),('ROAD_GANTRY','Road loading gantry'),('RAIL','Railway'),('GRID','Dotted grid')]
    for k,(l,s) in enumerate(legend):yy=515-k*10;pl((X+6,yy),(X+35,yy),l);pt(s,X+42,yy-1,3)
    section(264,97,'LAND AND ROADS',[f'Land: {W:.0f} x {H:.0f} m = {W*H:,.0f} m2',f'Area: {W*H/4046.8564:.2f} acres',f'Road area: {data["road_area_m2"]:,.0f} m2',f'Road width 8 m',f'Min battery-limit to road edge: {data["min_road_setback_m"]:.2f} m',f'Future reserve: {reserve.area:,.0f} m2 ({reserve.area/boundary.area:.2%})'])
    section(146,118,'DRAWING CONTROL',[f'NUMBER: MT-V40-{option}-001 | REV 00',f'A0 LANDSCAPE | SCALE 1:{scale}', 'Model millimetres; displayed dimensions metres','Drafting references: Panchgram / SMT / Jogighopa','OISD-244 embedded rules; 118 fallback conditional','Checked / approved: PENDING','No statutory approval or feasible ranking.'])
    # tables in lower strip 20-138; values are sourced from actual review.
    def table(x,y,w,title,heads,rows,widths,rh=8):
        return native_schedule(P,x,y,w,title,heads,rows,widths,row_height=rh,title_height=12)
    table(30,20,377,'DYKE CAPACITY - HYPOTHETICAL FLAT-FLOOR BASIS',['DYKE','INNER m2','REQ m3','NET m3','FREE m3','STATUS'],[[d['dyke'],f'{d["inside_area_m2"]:.0f}',f'{d.get("required_m3",0):.0f}',f'{d.get("net_m3",0):.0f}',f'{d.get("freeboard_volume_m3",0):.0f}',d['status']] for d in ds],[67,65,65,65,65,50],rh=12)
    # Summary of actual governing clearances for user-requested facility pairs.
    tanks_by_service={s:[f['id'] for f in fac if f.get('service')==s] for s in ('MS','HSD','ETHANOL','BIODIESEL')}
    def nearest(ids,targets):
        rr=[p for p in r['pairs'] if (p['from_id'] in ids and p['to_id'] in targets or p['to_id'] in ids and p['from_id'] in targets) and p['margin_m'] is not None]
        return min(rr,key=lambda p:p['margin_m'])
    selected=[nearest(tanks_by_service[s],targets) for targets in (['CR-01'],['FW-01','FW-02'],['FWPH']) for s in ('MS','HSD')]+[nearest(['ETP-01'],['SS-01']),nearest(tanks_by_service['ETHANOL'],['ETP-01']),nearest(tanks_by_service['BIODIESEL'],['ETP-01'])]
    table(415,20,510,'SELECTED SAFETY DISTANCES - ALL PAIRS IN CSV',['FROM','TO','REQ m','ACTUAL m','MARGIN m','STATUS'],[[p['from_id'],p['to_id'],f'{p["required_m"]:.1f}',f'{p["actual_m"]:.1f}',f'{p["margin_m"]:.1f}',p['status']] for p in selected],[89,89,70,75,77,110],rh=10)
    schedule=[]
    for service,ids in tanks_by_service.items():
        fs=[f for f in fac if f['id'] in ids]; f=fs[0]
        schedule.append([service,len(fs),f['circle'][2],f['height_m'],f'{f["safe_capacity_kl"]:.0f}',f'{sum(t["safe_capacity_kl"] for t in fs):.0f}'])
    table(30,96,377,'PRODUCT TANK SCHEDULE - HYPOTHETICAL BASIS',['SERVICE','QTY','DIA m','H m','SAFE KL/EA','TOTAL KL'],schedule,[77,42,48,48,80,82],rh=7)
    section(20,126,'REVIEW STATUS',['This concept is not a feasible release.','No fabricated approval; unresolved rules HOLD.','All facilities require multidisciplinary review.','Road / rail / piping / firewater design incomplete.','No yellow or facility area fills.','Tank roof / class / capacity need confirmation.'])
    replace_demo_column(doc,option,scale,revision='03',version='V4.3',description='Add emergency exit gate')
    doc.set_modelspace_vport((H+35)*1000,center=q((W/2,H/2)));fn=out/'plot_plan_A0.dxf';apply_grid_profile(doc,scale); doc.saveas(fn);draft=drafting_audit(ezdxf.readfile(fn),scale);(out/'drafting_qa.json').write_text(json.dumps(draft,indent=2));assert not draft['errors'],draft['errors'];re=ezdxf.readfile(fn);audit=re.audit();assert not audit.errors and not audit.fixes
    # Compare registered outlines and actual CAD circle count, road native arcs and dimensions.
    actual_arcs=len(re.modelspace().query('ARC[layer=="ROAD_EDGE"]'));assert actual_arcs==qa['edge_arc_count'];assert len(re.modelspace().query('HATCH'))==0
    data.update(native_dimensions=len(re.modelspace().query('DIMENSION')),native_road_arcs=actual_arcs,dxf_audit_errors=len(audit.errors),scale=scale);(out/'summary.json').write_text(json.dumps(data,indent=2))
    prepare_grid_export(re,scale); backend=pymupdf.PyMuPdfBackend();cfg=config.Configuration(background_policy=config.BackgroundPolicy.WHITE,color_policy=config.ColorPolicy.COLOR,lineweight_scaling=1)
    orig=RenderPipeline2d.get_vp_ltype_scale
    try:RenderPipeline2d.get_vp_ltype_scale=lambda self:1.0;Frontend(RenderContext(re),backend,config=cfg).draw_layout(re.layouts.get(P.name),finalize=True)
    finally:RenderPipeline2d.get_vp_ltype_scale=orig
    page=layout.Page(1189,841,layout.Units.mm,margins=layout.Margins.all(0));settings=layout.Settings(fit_page=False,scale=1,output_layers=True);(out/'plot_plan_A0.pdf').write_bytes(backend.get_pdf_bytes(page,settings=settings,render_box=BoundingBox2d([(0,0),(1189,841)])))
    grid_report=audit_grid_pdf(out/"plot_plan_A0.pdf");(out/"grid_pdf_qa.json").write_text(json.dumps(grid_report,indent=2));assert grid_report["status"]=="PASS",grid_report
    import fitz
    with fitz.open(out/'plot_plan_A0.pdf') as pdf:pdf[0].get_pixmap(dpi=100,alpha=False).save(out/'plot_plan.png')
    # Final deliverables: choose the smallest supported paper format at unchanged validated scale.
    # Keep A0 intermediate for reproducibility and one-sheet fallback.
    from adaptive_sheet import reflow_study
    selection=reflow_study(fn,out/'adaptive_sheet',sheet=sheet_mode,orientation=sheet_orientation,single_sheet=single_sheet)
    data['final_sheet']={k:selection[k] for k in ('sheet','orientation','sheet_count','scale','viewport_utilization')}
    (out/'summary.json').write_text(json.dumps(data,indent=2))
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--option',choices=list('ABC'),required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--render',action='store_true');p.add_argument('--params',type=Path,required=True);p.add_argument('--sheet',choices=['AUTO','A3','A2','A1','A0'],default='AUTO');p.add_argument('--orientation',choices=['AUTO','LANDSCAPE','PORTRAIT'],default='AUTO');p.add_argument('--single-sheet',action='store_true',default=True);a=p.parse_args();build(a.option,a.out,a.render,json.loads(a.params.read_text())[a.option],sheet_mode=a.sheet,sheet_orientation=a.orientation,single_sheet=a.single_sheet)
