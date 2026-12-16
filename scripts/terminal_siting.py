"""Owner marketing-terminal frontage requirements, not OISD numerical rules."""
import math
from shapely.geometry import Polygon,Point,LineString
from plot_compaction import physical
from reserve_rail import reserve_rows, rail_rows, rail_configuration_study

ROLES={'admin','fire_station','fw_tank','fw_pump','utility'}
SOURCE='Owner marketing-terminal frontage, control-room and rear product-tankage siting requirement'
REAR_SOURCE='Owner V3.3.0 rear product-tankage zoning; not an OISD numerical distance'

def rear_tankage_rows(model, boundary, origin, inward):
    """Full-footprint ordering along actual inward normal, independent of compass direction.

    Product dykes form the last occupied functional band. All registered non-product
    facilities (including rail) must be forward of that band. Water tanks are not
    product tankage. Roads, boundary, and empty future reserves are not comparators.
    No default exception for fixed rail interfaces or a user-selected plot size.
    """
    rows=[]
    def emit(id,status,reason,**metrics):
        rows.append(dict(id=id,status=status,reason=reason,source=REAR_SOURCE,**metrics))
    def footprint(f):
        g=Polygon(f['battery_limit_polygon']) if f.get('battery_limit_polygon') else physical(f)
        if g.is_empty or not g.is_valid or g.area<=0 or not boundary.covers(g):
            raise ValueError('Invalid/outside parcel footprint: '+str(f.get('id')))
        return g
    def span(g):
        values=[(x-origin[0])*inward[0]+(y-origin[1])*inward[1] for x,y in g.exterior.coords]
        return min(values),max(values)
    try:
        fs=model['facilities'];ts=[f for f in fs if f['category']=='tank'];ds=model.get('dykes',[])
        ids=[f['id'] for f in fs]+[d['id'] for d in ds]
        if len(set(ids))!=len(ids):raise ValueError('Duplicate facility/dyke ID')
        if not ts:raise ValueError('Product tank inventory missing')
        dyke_by_id={d['id']:d for d in ds};members={}
        for t in ts:
            if t.get('dyke') not in dyke_by_id:raise ValueError('Product tank dyke missing: '+t['id'])
            members.setdefault(t['dyke'],[]).append(t)
        if set(members)!=set(dyke_by_id):raise ValueError('Unclassified or empty dyke in register')
        dykespans={}
        for tag,tanks in members.items():
            g=footprint(dyke_by_id[tag]);lo,hi=span(g)
            for t in tanks:
                tg=footprint(t)
                if not g.covers(tg):raise ValueError('Tank footprint outside assigned dyke: '+t['id'])
                a,b=span(tg);lo=min(lo,a);hi=max(hi,b)
            dykespans[tag]=(lo,hi)
        other={f['id']:span(footprint(f)) for f in fs if f['category'] not in ('boundary','tank')}
        if not other:raise ValueError('Non-product facility register missing')
        last=max(other,key=lambda k:other[k][1]);limit=other[last][1]
        for tag,(lo,hi) in dykespans.items():
            margin=lo-limit
            emit('REAR-TANKAGE-'+tag,'MEETS_NUMERIC' if margin>=-1e-7 else 'FAIL',
                 'Entire product dyke lies behind all registered non-product facilities along the gate-inward axis; separate safety/access review mandatory' if margin>=-1e-7 else 'Product dyke is not wholly behind the last non-product facility; reposition tankage or other facility before ranking',
                 nearest_dyke_depth_m=round(lo,3),farthest_dyke_depth_m=round(hi,3),
                 governing_facility=last,governing_facility_depth_m=round(limit,3),ordering_margin_m=round(margin,3))
    except (KeyError,TypeError,ValueError,AssertionError,AttributeError) as e:
        emit('REAR-TANKAGE-BASIS','HOLD','Cannot establish complete rear-zone geometry: '+str(e))
    return rows

def review_siting(model):
    policy=model.get('terminal_siting')
    if policy is None:
        return [dict(id='FRONTAGE-BASIS',status='HOLD',reason='Marketing-terminal frontage policy and actual gate frontage not supplied',source=SOURCE),dict(id='REAR-TANKAGE-BASIS',status='HOLD',reason='Cannot determine rear without gate frontage',source=REAR_SOURCE)]
    rows=[]
    def emit(id,status,reason,**metrics):rows.append(dict(id=id,status=status,reason=reason,source=SOURCE,**metrics))
    fs=model['facilities'];side=policy.get('frontage_segment_m');depth=policy.get('frontage_depth_m');maxgate=policy.get('max_gate_distance_m')
    gates=[g for g in model.get('gates',[]) if g.get('role') in ('ENTRY','EXIT')];gatepoints=[]
    try:
        line=LineString(side);assert line.length>0 and depth>0 and maxgate>0
        boundary=next(physical(f) for f in fs if f['category']=='boundary');assert boundary.boundary.covers(line)
        roles={g['role'] for g in gates};assert roles=={'ENTRY','EXIT'} and len(gates)==2
        for g in gates:
            opening=LineString(g['opening_m']);assert line.covers(opening);gatepoints.append(opening.interpolate(.5,normalized=True))
    except (TypeError,ValueError,AssertionError,KeyError,StopIteration):
        emit('FRONTAGE-BASIS','HOLD','Missing/invalid gate-facing boundary, frontage depth or gate-distance criterion');emit('REAR-TANKAGE-BASIS','HOLD','Cannot determine rear without valid gate frontage');return rows
    # Inward unit normal from actual frontage and parcel interior, not an assumed compass direction.
    a,b=list(line.coords)[0],list(line.coords)[-1];dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy);u=(dx/length,dy/length);n=(-u[1],u[0]);mid=line.interpolate(.5,normalized=True);p=mid.coords[0]
    if not boundary.covers(Point(p[0]+n[0]*.01,p[1]+n[1]*.01)):n=(-n[0],-n[1])
    def projected(g,v):
        ps=[(x-a[0])*v[0]+(y-a[1])*v[1] for x,y in g.exterior.coords];return min(ps),max(ps)
    for role in ('admin','fire_station','fw_tank','fw_pump','utility'):
        if not any(f['category']==role for f in fs):emit('FRONTAGE-INVENTORY-'+role,'HOLD','Required facility missing from register')
    if not any(f.get('utility_role') in ('raw_water_tank','service_water_tank','water_tank') for f in fs):emit('FRONTAGE-WATER-INVENTORY','HOLD','Non-fire water tank inventory / geometry missing; no substitution by generic utility block')
    for f in fs:
        if f['category'] not in ROLES and f.get('utility_role') not in ('raw_water_tank','service_water_tank','water_tank'):continue
        g=physical(f);mn,mx=projected(g,n);near=min(g.distance(q) for q in gatepoints);ok=mn>=-1e-7 and mx<=depth+1e-7 and near<=maxgate+1e-7
        emit('FRONTAGE-'+f['id'],'MEETS_NUMERIC' if ok else 'FAIL','Full footprint in frontage zone and nearest gate distance within project screen; actual travel route and access remain HOLD',frontage_depth_actual_m=round(mx,3),frontage_depth_limit_m=depth,nearest_gate_m=round(near,3),nearest_gate_limit_m=maxgate)
    if policy.get('control_behind_admin_required'):
        admins=[physical(f) for f in fs if f['category']=='admin'];controls=[physical(f) for f in fs if f['category']=='control']
        if not admins or not controls:emit('CONTROL-BEHIND-ADMIN','HOLD','Admin or control room geometry missing')
        else:
            ok=any(projected(c,n)[0]>=projected(a,n)[1]-1e-7 and min(projected(c,u)[1],projected(a,u)[1])-max(projected(c,u)[0],projected(a,u)[0])>1e-7 for a in admins for c in controls)
            emit('CONTROL-BEHIND-ADMIN','MEETS_NUMERIC' if ok else 'FAIL','Control room lies further inward than admin, with overlapping frontage-axis projection; separate road block and OISD checks independent')
    rows.extend(rear_tankage_rows(model,boundary,a,n))
    rows.extend(reserve_rows(model,boundary,a,n))
    if model.get("rail_required", "rail_plan" in model):rows.extend(rail_rows(model))
    emit('FRONTAGE-ACCESS','HOLD','Confirm external approach, emergency access, actual driveway and travel distance, occupied building risk, wind and approved utility inventory')
    return rows

def review_study(models):
    """Check all three alternatives and require actual rear-aligned option, not a flag alone."""
    models=list(models);out=[]
    if len(models)!=3 or len({m.get('id') for m in models})!=3:
        return {'status':'FAIL','reason':'Three distinct option IDs required','rear_options':[]}
    rear=[];tankage_rear=[];failed=[];held=[]
    for m in models:
        rows=review_siting(m);failed.extend((m.get('id'),r['id']) for r in rows if r['status']=='FAIL');held.extend((m.get('id'),r['id']) for r in rows if r['status']=='HOLD')
        tank_rows=[r for r in rows if r['id'].startswith('REAR-TANKAGE-')]
        if tank_rows and all(r['status']=='MEETS_NUMERIC' for r in tank_rows):tankage_rear.append(m.get('id'))
        if any(r['id']=='CONTROL-BEHIND-ADMIN' and r['status']=='MEETS_NUMERIC' for r in rows):rear.append(m.get('id'))
    rail_study=rail_configuration_study(models) if any(m.get("rail_required", "rail_plan" in m) for m in models) else {"status":"MEETS_NUMERIC","reason":"Rail not requested; no rail inserted"}
    return {'status':'FAIL' if failed or not rear or rail_study['status']=='FAIL' else 'HOLD' if held or rail_study['status']=='HOLD' else 'MEETS_NUMERIC','rail_study':rail_study,'rear_options':rear,'rear_tankage_options':tankage_rear,'failed':failed,'held':held,'reason':'At least one explicitly reviewed rear-aligned control room; all options subject to access and engineering HOLDs'}
