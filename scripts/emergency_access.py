"""V4.3: gate register and physical road-opening screening in metres.
No external access, hazard, or swept-path certification is inferred from geometry.
"""
from collections import Counter
import math
from shapely.geometry import Polygon, LineString, shape
from shapely.ops import unary_union

SOURCE='OISD-STD-244 (Jan 2015) 6.1(c,e,f), 6.4.5(d); owner three-gate requirement'
TOL=1e-5

def review_emergency_access(model):
    rows=[]
    def emit(key,status,reason,**data):
        rows.append(dict(id='EG-'+key,status=status,reason=reason,source=SOURCE,**data))
    gates=model.get('gates',[])
    roles=Counter(g.get('role') for g in gates)
    if roles!=Counter({'ENTRY':1,'EXIT':1,'EMERGENCY_EXIT':1}) or len({g.get('id') for g in gates})!=3 or any(not g.get('id') for g in gates):
        emit('REGISTER','FAIL','Exactly one normal entry, one normal exit and one additional dedicated emergency exit with unique IDs required');return rows
    emit('REGISTER','MEETS_NUMERIC','Three distinct gate roles registered')
    try:
        boundary=next(f for f in model['facilities'] if f['category']=='boundary')
        site=Polygon(boundary['polygon']);assert site.is_valid and site.area>0
        segments={g['role']:LineString(g['opening_m']) for g in gates}
        for g in gates:
            s=segments[g['role']];w=g['width_m'];assert isinstance(w,(float,int)) and math.isfinite(w) and w>0 and s.is_valid and len(s.coords)==2 and abs(s.length-w)<=TOL and site.boundary.buffer(TOL).covers(s),f"Invalid boundary opening or width: {g['id']}"
        vals=list(segments.values());assert all(a.distance(b)>TOL for i,a in enumerate(vals) for b in vals[i+1:]),'Gate openings overlap'
    except (KeyError,ValueError,TypeError,StopIteration,AssertionError) as e:
        emit('OPENINGS','FAIL','Gate geometry invalid: '+str(e));return rows
    emit('OPENINGS','MEETS_NUMERIC','Three distinct openings on the registered boundary')
    e=segments['EMERGENCY_EXIT']; normal=unary_union([segments['ENTRY'],segments['EXIT']]);gap=e.distance(normal)
    limit=model.get('emergency_access_basis',{}).get('approved_gate_separation_m')
    if isinstance(limit,(int,float)) and math.isfinite(limit) and limit>0:
        emit('SEPARATION','MEETS_NUMERIC' if gap+TOL>=limit else 'FAIL','Owner-approved minimum gate separation; emergency risk review still required',actual_m=gap,required_m=limit)
    else:
        emit('SEPARATION','HOLD','OISD requires gate away from main gate but gives no universal numeric separation in this clause; approve site-specific location',actual_m=gap)
    width=model.get('road_width_m');ew=next(g['width_m'] for g in gates if g['role']=='EMERGENCY_EXIT')
    if not isinstance(width,(int,float)) or not math.isfinite(width) or width<=0:emit('WIDTH','HOLD','Emergency route road width not established')
    else:emit('WIDTH','MEETS_NUMERIC' if min(width,ew)>=3.5 else 'FAIL','One-way 3.5 m road minimum screening; emergency vehicle clear opening and actual swept path require review',road_width_m=width,gate_width_m=ew)
    try:
        road=shape(model['road_footprint']);assert road.is_valid and road.area>0
        # Interior connectivity only: external links cannot falsely join isolated internal roads.
        interior=road.intersection(site);assert interior.geom_type=='Polygon','Internal road footprint is disconnected'
        for k,s in segments.items():
            assert interior.buffer(TOL).covers(s),f'{k} not connected to internal road across entire gate opening'
        crossings=site.boundary.intersection(road)
        assert crossings.symmetric_difference(unary_union(vals)).length<TOL,'Unregistered or mismatched road/boundary opening'
        assert road.difference(site).buffer(TOL).covers(e),'Emergency road has no exterior approach stub'
        if model.get('future_reserve_polygon'):
            assert interior.intersection(shape(model['future_reserve_polygon'])).area<TOL,'Road encroaches on counted future reserve'
        emit('ROAD-CONNECTION','MEETS_NUMERIC','Gate openings match connected internal road footprint and emergency exterior stub; not proof of independent highway access')
    except KeyError:
        emit('ROAD-CONNECTION','HOLD','Actual road footprint unavailable')
    except (AssertionError,ValueError,TypeError) as ex:
        emit('ROAD-CONNECTION','FAIL',str(ex))
    emit('EXTERNAL-APPROACH','HOLD','Verify separate legal all-weather route to major road, crossing approvals, independent access if normal corridor blocked, flood level and offsite safe destination; an exterior stub is not evidence')
    emit('OPERABILITY','HOLD','Verify emergency route availability, gate opening mechanism, obstruction control, signage, pedestrian evacuation, fire tender swept paths, alternative access to each facility and QRA/wind scenarios')
    return rows
