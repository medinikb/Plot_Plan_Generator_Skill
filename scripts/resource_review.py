"""Additional supplied-edition screens. Explicit measurement bases; no certification.
Sources: 118 June 2025 T1 pp16–19; 144 Aug 2026 T-I pp14–16; 150 Sept 2021 §4 pp4–5.
Scope/geometry/classification remain conditional until approved. Unmapped pairs remain HOLD.
"""
import itertools, math
from shapely.geometry import Point, Polygon, MultiPoint, LineString, shape
from shapely.ops import unary_union

# Explicit physical categories only. No implicit equivalence of generic POL facilities to LPG equipment.
LPG={'lpg_shed':5,'lpg_truck':6,'lpg_wagon':7,'lpg_pump':9,'lpg_mcc':11,'lpg_non_lpg_shed':12,'lpg_receipt':14,'lpg_control':15,'lpg_msv':2,'lpg_mound':3}
# Selected fixed cells from Table I; unknown/conditional cells are not inferred.
T144={}
for a,b,v in [(5,5,15),(5,6,30),(5,7,50),(5,9,15),(5,10,60),(5,11,30),(5,12,30),(5,14,15),(5,15,30),(5,4,30),(6,4,30),(6,6,30),(6,7,50),(6,9,30),(6,10,60),(6,11,30),(6,12,30),(6,14,30),(6,15,30),(7,4,50),(7,7,50),(7,9,30),(7,10,60),(7,11,50),(7,12,50),(7,14,30),(7,15,50),(9,4,30),(9,10,60),(9,11,30),(9,12,30),(9,14,15),(9,15,30),(12,14,30),(14,15,16),(2,4,15),(2,5,15),(2,6,15),(2,7,15),(2,10,30),(2,11,30),(2,12,15),(2,14,15),(2,15,30),(3,3,5),(3,4,5)]:T144[tuple(sorted((a,b)))]=v
# 118 T1 selected unambiguous symmetric fixed cells; distinguish API/OWS from ETP.
T118={}
for a,b,v in [(3,10,60),(4,10,60),(5,10,60),(21,10,60),(10,2,30),(10,8,60),(10,9,60),(10,12,30),(10,13,12),(10,14,12),(10,16,60),(10,19,15),(10,20,30),(10,22,60),(3,18,60),(4,18,60),(5,18,60),(21,18,30),(3,20,30),(4,20,30),(5,20,30),(3,16,50),(4,16,50),(5,16,50),(3,17,60),(4,17,30),(5,17,15),(3,14,60),(4,14,30),(5,14,30),(3,19,30),(4,19,30),(5,19,30),(8,18,60),(8,20,30),(8,16,50),(8,14,60),(18,20,30),(18,16,60),(18,14,12),(18,19,12),(18,13,12),(20,13,30),(20,17,6),(20,14,30),(22,3,15),(22,4,15),(22,5,15),(22,21,15),(22,18,30),(22,17,45),(22,14,15),(22,19,30),(22,20,30),(22,8,15),(22,9,15),(22,2,30)]:T118[tuple(sorted((a,b)))]=v

def geom(f, *, lpg=False):
    c=f['category']
    if c in ('truck','lpg_truck'):
        if not f.get('bay_centres'):raise ValueError('bay centres missing')
        return MultiPoint(f['bay_centres'])
    if c in ('wagon','lpg_wagon'):
        if not f.get('track_centreline'):raise ValueError('track centreline missing')
        return LineString(f['track_centreline'])
    if c=='lpg_receipt':
        if not f.get('custody_transfer_points'):raise ValueError('custody-transfer points missing')
        return MultiPoint(f['custody_transfer_points'])
    if 'circle' in f:
        x,y,d=f['circle'];g=Point(x,y).buffer(d/2,quad_segs=128)
    elif 'polygon' in f:g=Polygon(f['polygon'])
    else:raise ValueError('required physical geometry missing')
    if not g.is_valid or g.is_empty:raise ValueError('invalid geometry')
    if c=='boundary':return g.boundary
    if c=='lpg_msv':
        if not f.get('rov_points'):raise ValueError('first exposed flange/ROV geometry missing')
        return unary_union([g,MultiPoint(f['rov_points'])])
    return g

def role118(f):
    c=f['category'];cl=f.get('petroleum_class')
    if c=='utility' and 'WATER TANK' in f.get('service','').upper():return None # utility package is not automatically a water tank
    if c=='tank':return {'A':3,'B':4,'C':5,'excluded':21}.get('A' if f.get('service','').upper()=='ETHANOL' else cl)
    return {'control':2,'truck':8,'wagon':8,'lpg_truck':9,'lpg_wagon':9,'fire_station':10,'rail_spur':12,'boundary':13,'admin':14,'warehouse':14,'service':14,'cooling_tower':15,'api_separator':16,'ows':16,'substation':17,'fw_tank':18,'fw_pump':18,'utility':19,'etp':20,'lpg_msv':22}.get(c)

def role144(f):
    c=f['category']
    if c in LPG:return LPG[c]
    if c in ('boundary','admin','warehouse','service','etp','sewage_treatment'):return 4
    if c in ('fw_tank','fw_pump'):return 10
    if c=='rail_spur':return 8
    return None

def review_resources(model):
    fs=model['facilities'];basis=model.get('basis',{});out=[]
    def add(id,status,reason,source):out.append(dict(id=id,status=status,reason=reason,source=source))
    def check(a,b,v,src,key):
        try:
            # Exact analytic circle-to-other distance for tanks, rather than polygon approximation.
            def base(f):
                if 'circle' in f and f['category']!='lpg_msv':
                    x,y,d=f['circle'];return Point(x,y),d/2
                return geom(f),0
            ga,ra=base(a);gb,rb=base(b);d=max(0,ga.distance(gb)-ra-rb)
            add(f'{key}-{a["id"]}-{b["id"]}','CONDITIONAL_FAIL' if d+1e-7<v else 'CONDITIONAL_MEETS',f'actual={d:.3f} m; minimum={v} m; margin={d-v:.3f} m; classification, source applicability and measurement basis require approval',src)
        except (ValueError,TypeError,KeyError) as e:add(f'{key}-{a["id"]}-{b["id"]}','HOLD',str(e),src)
    # 118 applies at >=1000 KL; unknown scope is held. Never silently override 244.
    caps=[f.get('safe_capacity_kl') for f in fs if f['category']=='tank'];known=sum(x for x in caps if isinstance(x,(int,float)) and math.isfinite(x) and x>0)
    explicit=basis.get('aggregate_storage_kl');agg=explicit if isinstance(explicit,(int,float)) and math.isfinite(explicit) else known
    if agg>=1000:
        for a,b in itertools.combinations(fs,2):
            x,y=role118(a),role118(b)
            if x is None or y is None:continue
            v=T118.get(tuple(sorted((x,y))))
            if v is not None:check(a,b,v,f'118 June 2025 T1 rows {x}/{y}, pp16–19; independent cross-screen, reconcile 244','R118')
        add('R118-SCOPE','HOLD','Aggregate storage screen >=1000 KL; confirm controlled applicability, precedence and any 244 differences; do not substitute stricter value without resolution','118 June 2025 §2; T1')
    elif not caps or any(not isinstance(x,(int,float)) for x in caps):add('R118-SCOPE','HOLD','Aggregate storage capacity incomplete','118 June 2025 §2')
    else:add('R118-SCOPE','HOLD','Known capacity below 1000 KL; confirm total and risk-assessment basis rather than automatically applying T1','118 June 2025 §2')
    for f in fs:
        if f['category']=='utility' and 'WATER TANK' in f.get('service','').upper():add('R118-'+f['id']+'-ROLE','HOLD','Raw/service water storage is not explicitly the Table 1 utility-package row; confirm applicable category and distance','118 T1 row 19')
    lpg=any(f['category'] in LPG for f in fs)
    if lpg:
        for a,b in itertools.combinations(fs,2):
            if a['category'] not in LPG and b['category'] not in LPG:continue
            x,y=role144(a),role144(b)
            if x is None or y is None:continue
            v=T144.get(tuple(sorted((x,y))))
            if v is not None:check(a,b,v,f'144 Aug 2026 Table I rows {x}/{y}, pp14–16; 150 Sept 2021 Table I where MSV applies','R144')
        for mound in [f for f in fs if f['category']=='lpg_mound']:
            mid=mound['id'];vs=[f for f in fs if f['category']=='lpg_msv' and f.get('mound_id')==mid]
            if not vs:add(mid+'-VESSELS','HOLD','Mound outline is not vessel shell; need each vessel diameter, physical outline, first exposed flange/ROV and capacity','150 §4.2 Table I; 144 Table I general note b')
            for a,b in itertools.combinations(vs,2):
                da,db=a.get('diameter_m'),b.get('diameter_m')
                if not all(isinstance(x,(int,float)) and x>0 for x in (da,db)):add(f'{a["id"]}-{b["id"]}-MSV','HOLD','Vessel diameters missing','150 §4.2.1');continue
                # Conservative 2 m for diameters other than exactly 2 m: 118 says up to 2 m; reconcile editions.
                check(a,b,1.5 if da==db==2 else 2,'150 Table I note 2; reconcile 118 T1 N18','MSV')
            try:
                road=shape(model['road_footprint']);g=geom(mound)
                cells=[Polygon(r) for p in ([road] if road.geom_type=='Polygon' else road.geoms) for r in p.interiors]
                found=any(c.covers(g) for c in cells)
                add(mid+'-ROAD-LOOP','HOLD' if found else 'FAIL','Enclosing road cell found; verify >=3.5 m clear width and two independent approach paths' if found else 'No road-bounded cell around mound','150 §4.1(f), §4.2.3')
            except (KeyError,ValueError,TypeError,AttributeError) as e:add(mid+'-ROAD-LOOP','HOLD','Road geometry missing/invalid: '+str(e),'150 §4.1(f), §4.2.3')
        add('LPG-SHED-FINGERS','HOLD','Need actual loading/unloading fingers, direction and collinear clearance; generic shed rectangle insufficient','144 Table I general note c')
        add('LPG-INTERFACE','HOLD','Separate LPG process inventory, hazardous areas, MSV/ROV, firewater scenarios, loading, road access and cross-POL applicability review required','144 §5; 150 §4; 118 §8.2')
    # Physical berm edge must be a separate geometric input, not a nominal road width.
    if model.get('road_berm_footprint'):
        try:
            from plot_compaction import battery_limits
            berm=shape(model['road_berm_footprint'])
            if not berm.is_valid or berm.is_empty:raise ValueError('invalid road including berm polygon')
            road=shape(model['road_footprint'])
            if not berm.buffer(1e-7).covers(road):raise ValueError('berm footprint must contain carriageway')
            for tag,g in battery_limits(model).items():
                d=g.distance(berm);v=model.get('owner_road_setback_m',15)
                if not isinstance(v,(int,float)) or not math.isfinite(v) or v<15:raise ValueError('owner setback invalid or below 15 m')
                add('BERM-'+tag,'CONDITIONAL_FAIL' if d+1e-7<v else 'CONDITIONAL_MEETS',f'actual={d:.3f} m; minimum={v} m; confirm designated battery limits and access exceptions','Owner 15 m to road including side berm; 118 T1 N1 for process units')
        except (ValueError,KeyError,TypeError,AssertionError) as e:add('BERM-GEOMETRY','HOLD',str(e),'Owner road-edge convention')
    else:add('BERM-GEOMETRY','HOLD','No explicit carriageway-plus-berm polygon; pavement-only clearance cannot close the owner requirement','Owner road-edge convention; refinery C2 general note 2')
    # Independent design review gates, not falsely claimed implemented calculations.
    for key,why,src in [('SITE','HFL, finished grade, natural streams, drainage, legal ROW, nearby receptors and wind data','118 §5/5.1; 141 for applicable pipeline ROW'),('FIRE','Fire scenario, demand, duration, usable inventory, pump redundancy and network coverage','117/244 §9 for POL; 116 for refinery; 144/150 for LPG'),('ELECTRICAL','Release sources, hazardous zones and classified road operating restrictions','113; 118 §3.3/5.1'),('LOGISTICS','Vehicle swept path, parking, queue, operating segregation and transport review','157; 244 §6'),('MAINTENANCE','PFD/P&ID flow, pipe/cable corridors, lifting and maintenance envelopes, grading and constructability','Bausbacher & Hunt Ch3/11/13; Pipe Drafting and Design Ch9/10')]:add('RESOURCE-'+key,'HOLD',why,src)
    return out
