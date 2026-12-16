"""V3.4 owner rules: rear reserve and railway capacity. Geometry in metres.
Numerical screening only; never statutory or rail-operational approval.
"""
import math
from shapely.geometry import Polygon, LineString, shape
from plot_compaction import physical

SOURCE='Owner V4.8: calculated rear future residual; railway alternatives where required; not an OISD numeric rule'
TOL=1e-6

def row(id,status,reason,**kw):return dict(id=id,status=status,reason=reason,source=SOURCE,**kw)
def positive(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>0
def nonnegative(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>=0

def gross_land_lower_bound(nonreserve_m2, minimum_percent=None):
    """No automatic reserve expansion. Only an explicit project requirement changes the bound."""
    if not positive(nonreserve_m2):raise ValueError('Positive non-reserve area required')
    if minimum_percent is None:return nonreserve_m2
    if not nonnegative(minimum_percent) or minimum_percent>=100:raise ValueError('Explicit minimum must be in [0,100)')
    return nonreserve_m2/(1-minimum_percent/100)

def reserve_rows(model,boundary,origin,inward):
    from future_land import calculate, geom, TOL
    try:
        r=calculate(model,boundary,origin,inward)
        out=[row('FUTURE-AREA','FAIL' if r['status']=='FAIL' else 'MEETS_NUMERIC','Calculated rear residual; no default minimum',land_m2=r['land_m2'],reserve_m2=r['future_m2'],reserve_pct=r['future_pct'],explicit_minimum_percent=r['explicit_minimum_percent']),row('FUTURE-REAR','MEETS_NUMERIC','Calculated behind all current facilities and current road/berm extent',rear_cutoff_depth_m=r['rear_cutoff_depth_m']),row('FUTURE-DEVELOPABILITY','HOLD','; '.join(r['holds']))]
        raw=model.get('future_reserve_polygon')
        if raw is not None:
            old=geom(raw);new=geom(r['polygon']) if r['polygon'] else Polygon()
            outside=old.difference(new).area
            if outside>TOL:out.append(row('FUTURE-DECLARED','FAIL','Declared reserve extends beyond calculated residual; redraw after excluding all occupied/road/restricted land',outside_m2=outside))
            elif new.difference(old).area>TOL:out.append(row('FUTURE-DECLARED','HOLD','Declared reserve undercounts calculated rear residual; refresh model and drawing'))
        elif r['future_m2']>TOL:out.append(row('FUTURE-DECLARED','HOLD','Calculate and register rear residual before CAD export'))
        return out
    except (KeyError,TypeError,ValueError,AttributeError,ArithmeticError) as e:return [row('FUTURE-BASIS','HOLD','Invalid or incomplete land basis: '+str(e))]

def rail_rows(model):
    """Check declared loading tracks against actual registered track envelopes and continuous geometry.
    Capacity = floor((loading interval length - end allowances)/wagon pitch), a conservative uniform-pitch screen.
    """
    plan=model.get('rail_plan')
    if not isinstance(plan,dict):return [row('RAIL-50-BASIS','HOLD','Missing track loading geometry, wagon pitch and end allowances; do not infer capacity from drawn rail pieces')]
    out=[]
    try:
        spurs=plan['loading_spurs'];pitch=plan.get('wagon_pitch_m');count=len(spurs);required=plan.get('required_wagons')
        if type(required) is not int or required<=0:return [row('RAIL-50-BASIS','HOLD','Explicit required wagon count is needed; no default capacity')]
        if count not in (1,2):return [row('RAIL-50-CONFIG','FAIL','Exactly one or two active loading spurs required',spur_count=count)]
        if not positive(pitch):return [row('RAIL-50-BASIS','HOLD','Approved/design-basis wagon pitch over couplers required')]
        registered={f['id']:f for f in model['facilities'] if f['category']=='rail_stabling' and f.get('rail_role') not in ('lead','shunting_only')}
        ids=[s['facility_id'] for s in spurs]
        if len(set(ids))!=count or set(ids)!=set(registered):return [row('RAIL-50-REGISTER','FAIL','Each active track must map to a distinct registered rail footprint; no uncounted or duplicate active track',spur_count=count)]
        boundary=next(physical(f) for f in model['facilities'] if f['category']=='boundary');lines=[];total=0;capacity=0
        for s in spurs:
            tag=s['facility_id'];n=s['assigned_wagons'];allow=s['end_clearances_m'];line=LineString(s['alignment_m']);load=LineString(s['loading_segment_m']);g=physical(registered[tag]);
            if not isinstance(n,int) or isinstance(n,bool) or n<=0 or len(allow)!=2 or not all(nonnegative(a) for a in allow):raise ValueError('Positive integer allocation and two explicit nonnegative end allowances required')
            if not line.is_simple or not load.is_simple or line.length<=TOL or load.length<=TOL or not g.is_valid or not boundary.covers(g) or not g.buffer(TOL).covers(line) or not line.buffer(TOL).covers(load):
                out.append(row('RAIL-50-'+tag,'FAIL','Continuous track and loading interval must lie inside actual registered alignment/parcel'));continue
            # A straight loading interval is the supported capacity-screen basis. Curved loading is not inferred.
            chord=LineString([load.coords[0],load.coords[-1]])
            if abs(chord.length-load.length)>TOL or not chord.buffer(TOL).covers(load):
                out.append(row('RAIL-50-'+tag,'HOLD','Curved loading length needs specific engineering assessment'));continue
            if any(line.intersection(other).length>TOL for other in lines):out.append(row('RAIL-50-'+tag,'FAIL','Active spur geometry duplicates/overlaps another counted track'));continue
            lines.append(line);net=max(0,load.length-sum(allow));cap=math.floor((net+TOL)/pitch);total+=n;capacity+=cap
            out.append(row('RAIL-50-'+tag,'MEETS_NUMERIC' if cap>=n else 'FAIL','Uniform-pitch geometric capacity screen only',assigned_wagons=n,capacity_wagons=cap,loading_length_m=load.length,net_loading_length_m=net,required_length_m=n*pitch+sum(allow),wagon_pitch_m=pitch))
        out.append(row('RAIL-50-ALLOCATION','MEETS_NUMERIC' if total==required and len(lines)==count and capacity>=required else 'FAIL','Project-specific wagon allocation in each option, independently length checked',spur_count=count,assigned_wagons=total,capacity_wagons=capacity))
        out.append(row('RAIL-50-OPERATIONS','HOLD','Verify rail authority approval, actual wagon mix, locomotive/lead/shunting length, points, gauge, gradients, curvature, loading platform and bay coverage, access, crossings and unloading operations'))
        return out
    except (KeyError,TypeError,ValueError,AttributeError,ArithmeticError,StopIteration) as e:return out+[row('RAIL-50-BASIS','HOLD','Incomplete/invalid railway design basis: '+str(e))]

def rail_configuration_study(models):
    supported={1:[],2:[]};unknown=[];bases=[]
    for m in models:
        rs=rail_rows(m);a=next((r for r in rs if r['id']=='RAIL-50-ALLOCATION'),None)
        if a and a['status']=='MEETS_NUMERIC' and not any(r['status']=='FAIL' for r in rs):
            supported[a['spur_count']].append(m.get('id'));bases.append((m['rail_plan']['wagon_pitch_m'],m['rail_plan']['required_wagons']))
        else:unknown.append(m.get('id'))
    status='FAIL' if len(set(bases))>1 else 'HOLD' if unknown else 'MEETS_NUMERIC' if supported[1] and supported[2] else 'FAIL'
    return dict(status=status,single_spur_options=supported[1],two_spur_options=supported[2],unresolved_options=unknown,reason='Where railway alternatives are requested, one single-spur and one two-spur option with common explicit wagon count and pitch required; all railway operation and safety holds retained')
