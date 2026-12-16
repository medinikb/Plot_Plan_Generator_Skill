"""Source-traceable OISD 244/118 screening. No compliance certification.
Input metres; explicit semantic categories, circular shells, bay-centre points and polygons.
No numerical pass for unresolved classification, exceptions or X cells.
"""
import argparse,csv,itertools,json,math
from collections import Counter
from pathlib import Path
from shapely.geometry import Point,Polygon,MultiPoint,LineString,shape
from shapely.ops import unary_union
R=json.loads((Path(__file__).resolve().parents[1]/'references/OISD_RULE_LIBRARY.json').read_text())

def finite(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def pos(v):return finite(v) and v>0

def geometry(f):
    if 'circle' in f:
        x,y,d=f['circle'];assert pos(d);return Point(x,y)
    if 'bay_centres' in f and f['bay_centres']:return MultiPoint(f['bay_centres'])
    if 'polygon' in f:
        g=Polygon(f['polygon']);assert g.is_valid and g.area>0;return g.boundary if f['category']=='boundary' else g
    if 'line' in f:return LineString(f['line'])
    raise ValueError('Missing geometry '+f['id'])
def radius(f):return f['circle'][2]/2 if 'circle' in f else 0

def distance(a,b):return max(0.,geometry(a).distance(geometry(b))-radius(a)-radius(b))
def cls(f):return 'A' if f.get('service','').upper()=='ETHANOL' else f.get('petroleum_class')
def cat(f,basis):
    c=f['category']
    if c=='tank':return 'tank_'+str(cls(f)) if cls(f) in ('A','B','C') else 'tank_unknown'
    if c=='control' and basis.get('receipt_mode') in ('road','rail','road_rail','other_nonpipeline'):return 'utility'
    if c in ('truck','wagon'):return 'bulk'
    if c in ('fw_tank','fw_pump'):return 'firewater'
    if c in ('admin','warehouse') and f.get('minimal_manning_no_hot_work') is True:return 'service'
    return c

def table_cell(name,a,b):
    t=R['tables'][name];k=t['keys'];return t['cells'][k.index(a)][k.index(b)] if a in k and b in k else None

def installation(basis,fac):
    tanks=[f for f in fac if f['category']=='tank'];ab=[f for f in tanks if cls(f) in ('A','B')];caps=[f.get('safe_capacity_kl') for f in ab]
    if any(radius(f)*2>9 for f in ab):return 'large'
    if caps and all(pos(x) for x in caps) and sum(caps)>5000:return 'large'
    if any(cls(f) not in ('A','B','C','excluded') for f in tanks):return None
    if not ab and tanks:return 'small'
    if caps and all(pos(x) for x in caps) and sum(caps)<5000:return 'small'
    return None

def result(v,source,condition='',conditional=False):return (v,source,condition,conditional)

def resolve(a,b,basis,inst):
    ca,cb=cat(a,basis),cat(b,basis); cats={ca,cb}; D=max(2*radius(a),2*radius(b)); d=min(2*radius(a),2*radius(b));source='244 Table 1 pp20-21';conditional=False; reasons=[]
    for f in (a,b):
        if f['category']=='tank' and f.get('classification_confirmed') is not True:conditional=True;reasons.append('product classification unapproved')
        if f.get('category_confirmed') is not True:conditional=True;reasons.append('facility category unapproved')
        if f['category']=='truck' and not f.get('bay_centres'):return result(None,source,'Truck bay centres missing; perimeter is not accepted')
        if f['category']=='control' and basis.get('receipt_mode') not in ('pipeline','road','rail','road_rail','other_nonpipeline'):conditional=True;reasons.append('receipt mode unresolved')
    def finish(v,s=source,n='',c=False):return result(v,s+' ['+ca+' / '+cb+']','; '.join(reasons+([n] if n else [])),conditional or c)
    if a['category']==b['category']=='tank':
        if not a.get('dyke') or not b.get('dyke'):return finish(None,'244 6.4.6(f)/T1 N4','Dyke membership missing')
        if a['dyke']!=b['dyke']:
            if cls(a) not in ('A','B','C') or cls(b) not in ('A','B','C'):return finish(max(D,30),'244 6.4.6(f)/T1 N4','Conventional petroleum screening only; excluded/unknown product applicability unresolved',True)
            return finish(max(D,30),'244 6.4.6(f)/T1 N4')
        if inst is None or not all(cls(f) in ('A','B','C') for f in (a,b)):return finish(None,'244 T3/T4','Installation/product class unresolved')
        if inst=='small':v=table_cell('244_T4',ca,cb);return finish(formula(v,D),'244 Table 4 pp24-25','X requires engineering judgement' if v=='X' else '')
        bothc=cls(a)==cls(b)=='C'
        if D<=50:v=max((D+d)/(6 if bothc else 4),6 if bothc else 10)
        elif bothc:v=(D+d)/4
        else:
            roofs=[f.get('roof_group') for f in (a,b)]
            if not all(x in ('fixed','floating') for x in roofs):return finish(None,'244 Table 3 p23','Roof group needed for tanks above 50 m')
            v=(D+d)/(4 if roofs==['floating','floating'] else 3)
        return finish(v,'244 Table 3 p23','Mixed C/A-B: stringent screening; confirm applicable combination' if 'C' in (cls(a),cls(b)) and not bothc else '', 'C' in (cls(a),cls(b)) and not bothc)
    if 'tank_unknown' in cats:return finish(None,source,'Petroleum class unresolved; do not guess biodiesel classification')
    if 'fire_station' in cats:
        other_f=b if ca=='fire_station' else a
        other=cb if ca=='fire_station' else ca
        if other_f['category']=='control':other='control'
        v=R['fire_station_118']['mapped'].get(other)
        return finish(v,'118 June 2025 Table 1 row 10 pp16-17; 244 T1 general note e','Fallback from supplied edition; verify currency and classification',True) if v is not None else finish(None,'118 Table 1 / 244 T1 note e','No unambiguous mapped fire-station rule; verify applicable source')
    if 'product_pump' in cats:
        other=cb if ca=='product_pump' else ca
        if other in ('utility','substation'):return finish(30,'244 T1 footnote p20')
        return finish(None,'244 T1/T2/T4','Pump house is not a flameproof motor or gantry; model motor and loading facilities separately')
    # T1 specific gantry-to-gantry and stabling notes take precedence over X in offsite tables.
    if ca==cb=='bulk':
        modes={a['category'],b['category']};return finish(15 if modes=={'truck'} else 50,source+' Note 5') if modes <= {'truck','wagon'} else finish(None,source+' Note 5','Loading modes unresolved')
    # 244 T4 governs listed small-installation pairs; T2 governs listed large-installation pairs.
    def off(f,c,large):
        if c in ('tank_A','tank_B') and large:return 'tank_AB'
        if f['category']=='truck':
            p=f.get('handled_class');return ('truck_AB' if p in ('A','B') else 'truck_C' if p=='C' else 'unknown') if large else 'truck_'+str(p)
        return c
    if inst in ('large','small'):
        tn='244_T2' if inst=='large' else '244_T4'; aa,bb=off(a,ca,inst=='large'),off(b,cb,inst=='large');v=table_cell(tn,aa,bb)
        if v is not None and v!='T3':
            n='';c=False
            if inst=='large' and 'boundary' in cats and ('tank_A' in cats or 'tank_B' in cats or 'tank_C' in cats):
                tank=a if a['category']=='tank' else b
                if tank.get('boundary_table2_note_g_verified') is not True:n='T2 general note g roof/protection applicability not confirmed';c=True
            if v=='X':n='X: engineering convenience; no fixed numerical limit'
            return finish(formula(v,D),tn.replace('_',' ')+' pp'+R['tables'][tn]['pages'],n,c)
    v=table_cell('244_T1',ca,cb)
    if v in ('N2','N3'):
        blast=basis.get('control_room_blast_resistant');base=60 if v=='N2' else 45
        return finish(30 if blast is True else base,source+' Note '+v[-1],'Blast design and pipeline receipt basis unresolved; conservative screening' if blast is None or basis.get('receipt_mode')!='pipeline' else '',blast is None or basis.get('receipt_mode')!='pipeline')
    if v=='N5':
        modes={a['category'],b['category']};return finish(15 if modes=={'truck'} else 50,source+' Note 5') if modes<= {'truck','wagon'} else finish(None,source+' Note 5','Loading modes unresolved')
    if v=='N6':return finish(50,source+' Note 6') if 'truck' in (a['category'],b['category']) else finish(None,source+' Note 6','Rail loading/stabling relationship requires review')
    if v=='MODE':
        bulk=a if a['category'] in ('truck','wagon') else b
        return finish(50 if bulk['category']=='truck' else 30,source+' asterisk','Confirm OWS versus other effluent/sludge facility applicability',True)
    if v=='T2':return finish(None,source,'Resolve T2/T4 installation type, loading class and applicability')
    if v=='X':return finish(None,source,'X: engineering convenience; no numeric compliance finding')
    return finish(v,source,'No mapped rule; additional standards/measurement basis required' if v is None else '')

def formula(v,D):
    if finite(v):return v
    return {'MAX_HALF_D_20':max(D/2,20),'HALF_D':D/2,'MIN_HALF_D_6':min(D/2,6),'MAX_D_4_5':max(D,4.5),'MAX_HALF_D_3':max(D/2,3)}.get(v)

def pair_rows(model):
    fac=model['facilities'];basis=model.get('basis',{});inst=installation(basis,fac);out=[]
    assert len({f['id'] for f in fac})==len(fac)
    for a,b in itertools.combinations(fac,2):
        try:actual=distance(a,b)
        except (ValueError,AssertionError,TypeError,KeyError):actual=None
        lim,src,n,cond=resolve(a,b,basis,inst)
        margin=None if actual is None or lim is None else actual-lim
        if margin is None:status='HOLD'
        elif margin< -1e-8:status='CONDITIONAL_FAIL' if cond else 'FAIL'
        else:status='CONDITIONAL_MEETS' if cond else 'MEETS_NUMERIC'
        out.append(dict(from_id=a['id'],to_id=b['id'],actual_m=None if actual is None else round(actual,4),required_m=lim,margin_m=None if margin is None else round(margin,4),status=status,source=src,measurement='shell/perimeter or nearest truck bay centre; metres',qualification=n))
    return out,inst

def minimum_flat_dyke_area(tanks, wall_height_m, liquid_depth_m, displacement_liquid_m3, displacement_crest_m3):
    """Minimum area interval for specified depth/freeboard, flat floor vertical walls.
    Other tank shell displacement is additional to input pad/wall/obstruction volumes.
    Does not determine layout dimensions or certify capacity.
    """
    if not tanks or not all(pos(t.get('complete_contents_kl')) and pos(radius(t)) for t in tanks):raise ValueError('Complete contents and diameters required')
    H,h,dl,dc=wall_height_m,liquid_depth_m,displacement_liquid_m3,displacement_crest_m3
    if not all(finite(x) for x in (H,h,dl,dc)) or not (1<=H<=2 and 0<h<H and H-h>=.2-1e-9 and 0<=dl<=dc):raise ValueError('Invalid normal dyke height, freeboard or displacement')
    largest=max(tanks,key=lambda t:t['complete_contents_kl']);a=sum(math.pi*radius(t)**2 for t in tanks if t is not largest)
    low=(largest['complete_contents_kl']+dl)/h;coef=H-h-.1*h;rhs=dc-dl-.1*dl
    if coef>1e-9:low=max(low,rhs/coef)
    elif abs(coef)<=1e-9 and rhs>1e-9:raise ValueError('Insufficient volumetric freeboard at chosen depth')
    elif coef< -1e-9 and low>rhs/coef+1e-9:raise ValueError('Insufficient volumetric freeboard at chosen depth')
    return a+low

def dyke_volume(d,tanks):
    """Vertical walls, level floor only; explicit displacement at liquid and crest.
    Reserve volume >=10% of calculated net capacity at liquid level, plus 0.2 m height.
    More complex grading/side slopes require elevation-volume data, not an invented flat floor.
    """
    required=['inside_area_m2','wall_height_m','liquid_depth_m','other_displacement_liquid_m3','other_displacement_crest_m3']
    if not tanks or any(cls(t) not in ('A','B','C') for t in tanks):return {'status':'HOLD','reason':'Excluded/unknown classification or empty dyke; separate spill-containment design required'}
    if any(not finite(d.get(k)) for k in required) or any(not pos(t.get('complete_contents_kl')) or not pos(t.get('safe_capacity_kl')) or not pos(t.get('height_m')) for t in tanks):return {'status':'HOLD','reason':'Internal area, tank height/complete contents/safe capacity, liquid depth and displacement volumes required'}
    if d.get('geometry_basis')!='vertical_walls_flat_floor':return {'status':'HOLD','reason':'Use graded elevation-volume integration for actual geometry'}
    A,H,h,dl,dc=[d[k] for k in required];largest=max(tanks,key=lambda t:t['complete_contents_kl']);others=[t for t in tanks if t is not largest];required_v=largest['complete_contents_kl'];a_other=sum(math.pi*radius(t)**2 for t in others)
    if not (A>a_other and 0<h<H and 0<=dl<=dc):return {'status':'FAIL','reason':'Invalid dyke geometry or displacement inputs'}
    if any(t['height_m']<H for t in others):return {'status':'HOLD','reason':'Other tank shell height below crest; use elevation-dependent model'}
    net=(A-a_other)*h-dl;crest=(A-a_other)*H-dc;free=crest-net
    try:min_area=minimum_flat_dyke_area(tanks,H,h,dl,dc)
    except ValueError:min_area=None
    errors=[];holds=[]
    if not 1<=H<=2:errors.append('wall height outside normal 1-2 m; special approval pathway not implemented')
    if H-h<.2-1e-9 or free<.1*net-1e-9:errors.append('freeboard height/volume insufficient')
    if net<required_v-1e-9:errors.append('largest tank contents exceed net capacity')
    roofs=[t.get('roof_group') for t in tanks];lim=120000 if all(r=='floating' for r in roofs) else 60000
    if any(r not in ('fixed','floating') for r in roofs):holds.append('roof classification unresolved')
    elif sum(t['safe_capacity_kl'] for t in tanks)>lim:errors.append('group safe capacity exceeds limit')
    if d.get('inputs_approved') is not True:holds.append('containment inputs unapproved')
    return dict(status='FAIL' if errors else 'HOLD' if holds else 'MEETS_NUMERIC',source='244 6.4.1(a,b)',largest_tank=largest['id'],required_m3=required_v,net_m3=net,freeboard_m=H-h,freeboard_volume_m3=free,net_crest_m3=crest,area_lower_bound_m2=min_area,errors=errors,holds=holds)

def review(model):
    pairs,inst=pair_rows(model);fac=model['facilities'];dykes=model.get('dykes',[]);basis=model.get('basis',{});gates=[]
    def gate(id,status,reason,source):gates.append(dict(id=id,status=status,reason=reason,source=source))
    if not dykes:gate('DYKE-REGISTER','HOLD','No dyke register supplied','244 6.4.1')
    road=None
    if model.get('road_footprint'):
        road=shape(model['road_footprint'])
        if not road.is_valid:raise ValueError('invalid road footprint')
    cells=[]
    if road is not None:
        polys=[road] if road.geom_type=='Polygon' else list(road.geoms)
        cells=[Polygon(r) for p in polys for r in p.interiors]
    for d in dykes:
        tag=d['id'];tanks=[f for f in fac if f['category']=='tank' and f.get('dyke')==tag];dr=dyke_volume(d,tanks);gate(tag+'-VOLUME',dr['status'],json.dumps(dr),'244 6.4.1')
        outer=Polygon(d['polygon']);inner=Polygon(d['inside_toe_polygon']) if d.get('inside_toe_polygon') else None
        if inner is None:gate(tag+'-AREA','HOLD','Actual clear internal toe polygon missing; outer footprint is not usable area','244 6.4.1(b)')
        elif not outer.covers(inner):gate(tag+'-AREA','FAIL','Inside toe polygon not contained by outer dyke','244 6.4.1(b)')
        elif finite(d.get('inside_area_m2')) and abs(d['inside_area_m2']-inner.area)>1e-6:gate(tag+'-AREA','FAIL','Containment area does not match inside toe geometry','244 6.4.1(b)')
        else:gate(tag+'-AREA','MEETS_NUMERIC','Internal polygon area '+str(round(inner.area,3))+' m2; verify grade and elevations','244 6.4.1(b)')
        gate(tag+'-TOE','HOLD' if inner is None or not tanks or any(not pos(t.get('height_m')) for t in tanks) else 'FAIL' if any(not inner.covers(geometry(t).buffer(radius(t))) or inner.boundary.distance(geometry(t))-radius(t)<t['height_m']/2-1e-8 for t in tanks) else 'MEETS_NUMERIC','Shell to inside toe >= half tank height; actual inner toe and height needed','244 6.4.4(d)')
        if road is None:status='HOLD';reason='No actual road footprint'
        else:
            enclosing=[c for c in cells if c.covers(outer)];siblings=[q['id'] for q in dykes if q['id']!=tag and any(c.covers(Polygon(q['polygon'])) for c in enclosing)]
            if not enclosing:status='FAIL';reason='No closed road-bounded cell encloses dyke (screening criterion)'
            elif siblings:status='FAIL';reason='No independent four-sided road block; shares cell with '+','.join(siblings)
            else:status='HOLD';reason='Enclosing road cell found; verify four-side proximity, access connections and fire vehicle reach'
        gate(tag+'-ROADS',status,reason,'244 6.4.1(a), 6.4.4(e); owner independent-block criterion')
        if len(tanks)>1:gate(tag+'-ROWS','HOLD','Verify maximum two rows and single row for tanks >=50,000 KL, grouping and access','244 6.4.2(d,e)')
        if len(tanks)>1:gate(tag+'-FIREWALL','HOLD','Verify internal firewall geometry, height and compartment grouping','244 6.4.3')
        if any(t.get('service','').upper()=='ETHANOL' for t in tanks) and len(tanks)>1 and any(t.get('service','').upper()!='ETHANOL' for t in tanks):gate(tag+'-ETHANOL','FAIL','Ethanol not positively segregated','244 8.12 B(vii)')
        for t in tanks:
            h=t.get('height_m');gate(t['id']+'-HEIGHT','HOLD' if not pos(h) else 'FAIL' if h>min(1.5*radius(t)*2,20) else 'MEETS_NUMERIC','Tank height <= min(1.5D,20 m)','244 6.4.4(a)')
    for t in fac:
        if t['category']=='tank' and not any(d['id']==t.get('dyke') for d in dykes):gate(t['id']+'-DYKE','HOLD','Tank dyke missing','244 6.4.1')
    # Mandatory owner segregation for independent incompatible functional blocks.
    for a,b in itertools.combinations([f for f in fac if f['category'] in ('etp','substation','admin','control')],2):
        if any(c.covers(geometry(a)) and c.covers(geometry(b)) for c in cells):gate(a['id']+'-'+b['id']+'-BLOCK','FAIL','Incompatible independent functions share road cell under owner requirement','Owner block segregation; 244 6.1/6.3 and T1')
    width=model.get('road_width_m');gate('ROAD-MIN-WIDTH','HOLD' if not pos(width) else 'FAIL' if width<3.5 else 'MEETS_NUMERIC','Minimum 3.5 m; design vehicle width/gradient/radii remain HOLD','244 6.1(c,f)')
    # Owner project criterion: designated battery limits to actual road surface edge.
    from plot_compaction import road_setbacks
    try:
        for rr in road_setbacks(model,15):
            gate('ROAD-SETBACK-'+rr['id'],rr['status'],json.dumps(rr),rr['source'])
        if model.get('battery_limits_approved') is not True:
            gate('ROAD-BATTERY-LIMIT-BASIS','HOLD','Verify designated battery limits, side berm extent and driveway/rail interface exceptions; demo uses physical outer footprints as proxies','Owner 15 m criterion; 118 T1 N1 where applicable')
    except (KeyError,ValueError,AssertionError,TypeError) as e:
        gate('ROAD-SETBACK','HOLD','Geometry unavailable or invalid: '+str(e),'Owner 15 m criterion')
    from terminal_siting import review_siting
    for rr in review_siting(model):
        gate(rr['id'],rr['status'],json.dumps(rr),rr['source'])
    from emergency_access import review_emergency_access
    for rr in review_emergency_access(model):
        gate(rr['id'],rr['status'],json.dumps(rr),rr['source'])
    from resource_review import review_resources
    for rr in review_resources(model):
        gate(rr['id'],rr['status'],rr['reason'],rr['source'])
    # Access obligations are hard constraints, not a road-economy penalty.
    from block_access import review_block_access
    for rr in review_block_access(model):
        gate(rr['id'],rr['status'],json.dumps(rr),rr['source'])
    # Owner road economy check: no unexplained adjacent parallel collectors.
    if road is not None:
        from shared_corridor import review_parallel_corridors
        try:
            pr=review_parallel_corridors(model)
            gate('ROAD-SHARED-CORRIDOR','FAIL' if pr['status']=='REVIEW' else 'HOLD' if pr['status']=='HOLD' else 'MEETS_NUMERIC',json.dumps(pr),'Owner shared-corridor screening; not an OISD road-spacing limit')
        except (ValueError,KeyError,TypeError,AssertionError) as exc:
            gate('ROAD-SHARED-CORRIDOR','HOLD',str(exc),'Owner shared-corridor screening')
    # Explicit unresolved disciplines. Evidence must be supplied and approved outside this calculator.
    hold_items={'SOURCE_CURRENCY':'Controlled edition/current amendments and statutory precedence','INVENTORY':'Complete approved facility inventory and classifications','FIREWATER':'Demand, duration, redundancy, capacity and hydraulic design (244 section 9/117)','HAZARDOUS_AREA':'Hazardous area plan and electrical zoning (113/IS 5572)','CONTROL_ROOM':'Receipt mode, blast/occupancy/QRA, 163','WIND_GRADE':'Wind rose, upwind firewater/admin/control and drainage levels','EMERGENCY_ACCESS':'Separate emergency gate/location, alternative access, swept path','ETHANOL_ALLIED':'Positive segregation of ethanol allied systems','DRAINAGE':'Impervious dyke, grading, tertiary containment, OWS/ETP discharge','OTHER_STANDARDS':'Unmapped facilities and applicable 118/117/163/157/156/statutory requirements','PIPING_RAIL':'Pipe corridors, rail operation, crossings, loading and motor details','INDEPENDENT_REVIEW':'Independent multidisciplinary and statutory review'}
    for k,v in hold_items.items():gate(k,'HOLD',v,'Applicable source and approved evidence required')
    counts=dict(Counter(x['status'] for x in pairs));gc=dict(Counter(x['status'] for x in gates));reject=any(counts.get(s,0) or gc.get(s,0) for s in ('FAIL','CONDITIONAL_FAIL'))
    return dict(option=model.get('id'),installation=inst,pair_count=len(pairs),pair_counts=counts,gate_counts=gc,status='REJECT_OR_REDESIGN' if reject else 'HOLD',eligible_for_optimization=False,rule_library_version=R['version'],pairs=pairs,gates=gates,limitations=['Supplied-edition numerical screening only; source currency and independent verification mandatory.','No full OISD compliance claim; unresolved rules and source data never auto-pass.'])

def write_report(model,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);r=review(model)
    (out/'oisd_review.json').write_text(json.dumps(r,indent=2));
    for key in ('pairs','gates'):
        rows=r[key]
        if rows:
            with (out/f'oisd_{key}.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--out',required=True);p.add_argument('--require-feasible',action='store_true');a=p.parse_args();r=write_report(json.loads(Path(a.input).read_text()),a.out);print(json.dumps({k:v for k,v in r.items() if k not in ('pairs','gates')},indent=2));return 2 if a.require_feasible and not r['eligible_for_optimization'] else 0
if __name__=='__main__':raise SystemExit(main())
