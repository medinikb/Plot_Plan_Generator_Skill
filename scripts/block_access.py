"""V4.7: mandatory functional block access before road-economy screening.
Geometry in metres. Closed cells and unobstructed directional sightlines are
planning screens, not fire tender swept-path or statutory approval.
"""
from shapely.geometry import Polygon, LineString, Point, shape
from shapely.ops import unary_union
from plot_compaction import battery_limits

SOURCE='OISD-118 (June 2025) 4.0(b,c,e), 7.1.4(d); 244 6.1(e,f), 6.4.4(e), 6.4.5(a); 144 (2026) 5.7.1; 150 4.1(f), 4.2.3; owner independent block policy'
# LPG shed isolation is an owner planning criterion; the standards require access,
# not a universal separate rectangular loop around every building.
INDEPENDENT={'process_unit','etp','lpg_mound','lpg_shed','lpg_pump','lpg_receipt','lpg_truck','lpg_wagon'}
POL_HANDLING={'truck','manifold','product_pump','ug_group','vru'}
TOL=1e-6

def review_block_access(model):
    rows=[]
    def add(id,status,reason,**kw): rows.append(dict(id='BA-'+id,status=status,reason=reason,source=SOURCE,**kw))
    try:
        blocks=battery_limits(model); cats={f['id']:f.get('category') for f in model['facilities']};
        req={k:[k] for k in blocks if cats.get(k) in INDEPENDENT or k in {d['id'] for d in model.get('dykes',[])}}
        # Optional explicit approved functional groups for POL handling; do not let this override independent units.
        groups=model.get('functional_road_blocks',[]); seen=set()
        for b in groups:
            members=b['members']; key=b['id']
            if not members or len(set(members))!=len(members) or any(x not in blocks for x in members) or any(x in seen for x in members) or key in req or any(x in req for x in members):
                add('REGISTER','FAIL','Invalid or overlapping functional block; mandatory independent units cannot be merged'); return rows
            seen.update(members);req[key]=members
            if b.get('approved') is not True: add(key+'-BASIS','HOLD','Functional grouping and access basis require multidisciplinary approval')
        ungrouped=[k for k,c in cats.items() if c in POL_HANDLING and k in blocks and k not in seen and k not in req]
        if ungrouped: add('POL-REGISTER','HOLD','Register POL handling blocks and required road faces, including gantry access/driveways and two approaches: '+', '.join(ungrouped))
        if not req: return rows
        if not model.get('road_footprint'): add('GEOMETRY','HOLD','Road footprint missing');return rows
        road=shape(model['road_footprint']); assert road.is_valid and road.area>0
        ps=[road] if road.geom_type=='Polygon' else [p for p in road.geoms if p.geom_type=='Polygon']
        cells=[Polygon(r) for p in ps for r in p.interiors]
        span=max(road.bounds[2]-road.bounds[0],road.bounds[3]-road.bounds[1])*3+1
        for key,members in req.items():
            g=unary_union([blocks[k] for k in members]); enclosed=[c for c in cells if c.buffer(TOL).covers(g)]
            if not enclosed:
                add(key+'-CELL','FAIL','No complete road-bounded functional block; create connected perimeter and intermediate links',members=members);continue
            cell=min(enclosed,key=lambda c:c.area)
            other=[k for k,h in blocks.items() if k not in members and cell.intersection(h).area>TOL]
            add(key+'-CELL','FAIL' if other else 'MEETS_NUMERIC',('Shared enclosure contains unrelated battery limits: '+', '.join(other)) if other else 'Independent closed road cell found; no unrelated battery limits in cell',members=members,other_facilities=other,cell_area_m2=cell.area)
            # Midpoint directional screen in the local orthogonal model; no assertion for rotated/irregular footprints.
            x0,y0,x1,y1=g.bounds;cx,cy=(x0+x1)/2,(y0+y1)/2
            if not g.equals(g.envelope):
                add(key+'-FACES','HOLD','Nonrectangular/grouped block: verify approved access faces against actual perimeter and vehicle paths');continue
            for side,p,v in [('WEST',(x0,cy),(-1,0)),('EAST',(x1,cy),(1,0)),('SOUTH',(cx,y0),(0,-1)),('NORTH',(cx,y1),(0,1))]:
                ray=LineString([p,(p[0]+span*v[0],p[1]+span*v[1])]); hit=ray.intersection(road);dist=None if hit.is_empty else Point(p).distance(hit)
                obstacles=[]
                if dist is not None:
                    strip=LineString([p,(p[0]+dist*v[0],p[1]+dist*v[1])]);obstacles=[k for k,h in blocks.items() if k not in members and strip.intersection(h).length>TOL]
                status='FAIL' if dist is None or obstacles else 'HOLD' if dist>float(model.get('owner_access_review_distance_m',20.5))+TOL else 'MEETS_NUMERIC'
                reason='No facing road' if dist is None else 'Intervening facility obstructs direct access: '+', '.join(obstacles) if obstacles else 'Long access gap; verify access/firefighting reach (owner review trigger, not statutory maximum)' if status=='HOLD' else 'Unobstructed directional geometric screen only'
                add(key+'-'+side,status,reason,actual_m=None if dist is None else round(dist,3),obstructions=obstacles)
        add('FIRE-ROUTES','HOLD','Verify each block has two usable approach routes under a single blocked road, design vehicle swept paths, pavement clear width, berms, hazard zones and firefighting reach; closed cells alone are not proof')
        if any(c in INDEPENDENT and str(c).startswith('lpg_') for c in cats.values()) and any(c=='tank' for c in cats.values()):
            add('POL-LPG-INTERFACE','HOLD','Verify common separating wall and LPG emergency access per OISD-144 5.7.3 and 5.7.5; shared collectors must not bypass required segregation')
    except (KeyError,ValueError,TypeError,AssertionError) as e: add('GEOMETRY','HOLD','Invalid or incomplete block geometry: '+str(e))
    return rows
