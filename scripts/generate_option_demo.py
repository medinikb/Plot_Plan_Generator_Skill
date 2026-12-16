from grid_profile import apply as apply_grid_profile, prepare_export as prepare_grid_export, audit as audit_grid_profile, pdf_audit as audit_grid_pdf
from drafting_profile import install as install_drafting, text_attrs, legacy_role, dimension_overrides, audit as drafting_audit
import math, csv, json, argparse
from pathlib import Path
import ezdxf
from ezdxf.enums import TextEntityAlignment
from ezdxf.addons.drawing import Frontend, RenderContext, config, layout, pymupdf
from ezdxf.math import BoundingBox2d
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from access_checks import validate_access
import road_junction as junction
from road_network_integrated import build_network
from reference_checks import review as reference_review
from sheet_template import build as build_sheet
from oisd_review import write_report as write_oisd_report
from shapely.geometry import mapping
parser=argparse.ArgumentParser(description='Fixed-geometry nine-tank CAD demonstration; not an approved design')
parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[1]/'output'/'cad-demo')
parser.add_argument('--option',choices=['A','B','C','D','E','F'],required=True)
parser.add_argument('--screen-only',action='store_true')
args=parser.parse_args(); OPTION=args.option
OUT=args.out; OUT.mkdir(parents=True,exist_ok=True)
STANDARD=json.loads((Path(__file__).resolve().parents[1]/'references'/'CAD_STANDARD.json').read_text())
GRID=STANDARD['layers']['GRID']
SCALE=500
D=build_sheet(SCALE); D.units=4; D.header['$MEASUREMENT']=1; D.header['$LUNITS']=2; D.header['$LUPREC']=0
D.layouts.rename('A0_SMT_PROFILE','A0-OVERALL-PLOT-PLAN'); P=D.layouts.get('A0-OVERALL-PLOT-PLAN'); M=D.modelspace()
# Retain native template frame and zones, replace all placeholder panels and viewport.
for e in list(P):
    if e.dxf.layer not in ('DRAWING_BORDER','SHEET_ZONE') and not (e.dxftype()=='VIEWPORT' and e.dxf.id==1): P.delete_entity(e)
D.layouts.set_active_layout(P.name)
ALIAS={'LAND-LIMIT':'PLOT_BOUNDARY','TRAFFIC':'FLOW_ARROW','BOUNDARY':'BOUNDARY_WALL','FENCE':'BOUNDARY_FENCE','ROAD':'ROAD_EDGE','ROAD-CENTRE':'ROAD_CENTER','RAIL-SLEEPER':'RAIL_SLEEPER','DYKE':'DYKE_WALL','TANK':'TANK_OUTLINE','CENTER':'EQUIPMENT_CENTER','FACILITY':'BUILDING','PIPE-RACK':'PIPE_RACK','GREEN':'GREEN_BELT','DIM':'DIMENSION','SHEET':'TITLE_BLOCK','SHEET-TEXT':'SHEET_NOTE'}
def lname(name): return ALIAS.get(name,name)
D.header['$LTSCALE']=1
# Paper-space linetype scaling uses the shared paper-mm patterns; renderer handles viewport scaling.
# Check actual AutoCAD plot configuration independently before formal issue.
D.header['$PSLTSCALE']=1
S=1000
shift=(0,0)
q=lambda p:((p[0]+shift[0])*S,(p[1]+shift[1])*S)
def gbox(x,y,X,Y): return box(x+shift[0],y+shift[1],X+shift[0],Y+shift[1])
swap=OPTION in ('A','D')
west=(145,0) if swap else (0,0)
mid=(-166,0) if swap else (0,0)
ms_y=8 if OPTION=='C' else 4 if OPTION=='F' else -3 if OPTION=='E' else 3 if OPTION=='D' else 0
hsd_y=5 if OPTION=='C' else -2 if OPTION=='F' else 0
def poly(pts,l='FACILITY',close=False): return M.add_lwpolyline([q(p) for p in pts],close=close,dxfattribs={'layer':lname(l),'ltscale':1})
def line(a,b,l='FACILITY'): return M.add_line(q(a),q(b),dxfattribs={'layer':lname(l),'ltscale':1})
def rect(x,y,w,h,l='FACILITY'): return poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],l,True)
def circ(x,y,r,l='TANK'): return M.add_circle(q((x,y)),r*S,dxfattribs={'layer':lname(l)})
def text(s,x,y,h=1.4,align='center',rot=0,l='TEXT'):
    t=M.add_text(s,dxfattribs={**text_attrs(legacy_role(h*S/SCALE,lname(l),True),SCALE),'layer':lname(l),'rotation':rot}); t.set_placement(q((x,y)),align=TextEntityAlignment.MIDDLE_CENTER if align=='center' else TextEntityAlignment.LEFT); return t
def ptext(s,x,y,h=3.1,align='left'):
    t=P.add_text(s,dxfattribs={**text_attrs(legacy_role(h)), 'layer':'SHEET_NOTE'}); t.set_placement((x,y),align=TextEntityAlignment.MIDDLE_CENTER if align=='center' else TextEntityAlignment.LEFT); return t
def pl(a,b): P.add_line(a,b,dxfattribs={'layer':'TITLE_BLOCK'})
def pr(x,y,w,h): P.add_lwpolyline([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],close=True,dxfattribs={'layer':'TITLE_BLOCK'})
# Native dimension entities, metres displayed, model geometry in mm.
OV={'dimlfac':0.001,'dimtxt':1250,'dimasz':1100,'dimexo':450,'dimexe':650,'dimgap':400,'dimdec':1,'dimzin':8,'dimpost':'<> m','dimclrd':7,'dimclre':7,'dimclrt':7,'dimtad':1,'dimscale':1}
OV.update(dimension_overrides(D,SCALE))
def dim(a,b,base,angle=0):
    d=M.add_linear_dim(base=q(base),p1=q(a),p2=q(b),angle=angle,override=OV,dxfattribs={'layer':'DIMENSION'}); d.render(); return d
def diameter(x,y,r,angle=35):
    d=M.add_diameter_dim(center=q((x,y)),radius=r*S,angle=angle,override={**OV,'dimpost':'<> m'},dxfattribs={'layer':'DIMENSION'}); d.render()
# Site
if OPTION in ('A','D'):
    bottom,top=(12,289) if OPTION=='A' else (8,296)
    boundary=[(0,bottom),(420,bottom),(420,top),(0,top)]
elif OPTION=='C':
    bottom,top=0,308; boundary=[(0,bottom),(420,bottom),(420,top),(0,top)]
else:
    bottom,top=0,300; boundary=[(0,0),(400,0),(420,40),(420,270),(390,300),(0,300)]
reserve_box=box(28,286,392,303) if OPTION=='C' else box(337,156,394,173)
view_y=153 if OPTION=='C' else (bottom+top)/2
site=Polygon(boundary); poly(boundary,'LAND-LIMIT',True)
inner=site.buffer(-3,join_style=2)
# Green belt shown as reserved strip, not regulatory width
belt=site.buffer(-8,join_style=2)
for i,(x,y) in enumerate(boundary):
    circ(x,y,0.7,'BOUNDARY'); text(chr(65+i),x+(3 if x<300 else -3),y+(4 if y<150 else -4),1.6)
# Coordinate grid near perimeter, local origin
for x in range(0,421,50):
    line((x,bottom-3),(x,top+3),'GRID'); text(f'E {x:03d}',x,top+5.5,1.15,l='GRID_LABEL')
for y in range(math.ceil(bottom/50)*50,top+1,50):
    line((-3,y),(423,y),'GRID'); text(f'N {y:03d}',-5,y,1.15,rot=90,l='GRID_LABEL')
# Explicit illustrative road inputs: no approved road design radius supplied.
# Northeast 45-degree dogleg replaced by one orthogonal bend to use supported exact module.
nodes={'J01':(17,72),'J02':(183,72),'J03':(328,72),'J04':(403,72),
       'J05':(17,177),'J06':(183,177),'J07':(183,151),'J08':(328,151),'J09':(403,151),
       'J10':(17,276),'J11':(183,276),'J12':(328,276),'J13':(403,276),
       'ENTRY':(430,72),'EXIT':(430,151)}
links=[('J01','J02'),('J02','J03'),('J03','J04'),('J04','ENTRY'),('J04','J09'),('J09','EXIT'),('J09','J13'),('J13','J12'),('J12','J11'),('J11','J10'),('J10','J05'),('J05','J01'),('J05','J06'),('J06','J11'),('J06','J07'),('J07','J02'),('J07','J08'),('J08','J09'),('J08','J03'),('J08','J12')]
if swap:
    nodes={'L0':(17,72),'L1':(17,151),'L2':(17,276),'M0':(162,72),'M1':(162,151),'M2':(162,177),'M3':(162,276),'R0':(328,72),'R1':(328,151),'R2':(328,177),'R3':(328,276),'E0':(403,72),'E1':(403,151),'E2':(403,276),'ENTRY':(430,72),'EXIT':(430,151)}
    links=[('L0','M0'),('M0','R0'),('R0','E0'),('E0','ENTRY'),('E0','E1'),('E1','EXIT'),('E1','E2'),('E2','R3'),('R3','M3'),('M3','L2'),('L2','L1'),('L1','L0'),('L1','M1'),('M0','M1'),('M1','M2'),('M2','M3'),('M2','R2'),('R0','R1'),('R1','R2'),('R2','R3'),('R1','E1')]
models,road,road_paths,network_spec,network_qa=build_network(nodes,links,8,6,12)
for model in models.values(): junction.emit(model,D)
for e in M.query('*[layer=="ROAD_CENTER"]'): e.dxf.ltscale=1
# Road radii are retained in native ARC geometry and engineering records only.
gates=[{'id':'G-01','role':'ENTRY','width_m':8,'opening_m':[(420,68),(420,76)]},{'id':'G-02','role':'EXIT','width_m':8,'opening_m':[(420,147),(420,155)]}]
# Existing access checker uses sampled centreline buffers; independently verify actual stitched footprint.
access_review=validate_access(boundary,road_paths,gates,8)
expected=unary_union([LineString(g['opening_m']) for g in gates]); actual=site.boundary.intersection(road)
assert expected.symmetric_difference(actual).length<1e-6
for ring,layer_name in [(site.boundary,'BOUNDARY'),(inner.boundary,'FENCE'),(belt.boundary,'GREEN')]:
    remaining=ring.difference(road)
    for part in (remaining.geoms if hasattr(remaining,'geoms') else [remaining]):
        if part.geom_type=='LineString': poly(list(part.coords),layer_name)
# Width dimensions are placed on actual straight road cross-sections below.
# Tanks and dykes
T=[]; F={}; DYK={}
def facility(tag,label,x,y,w,h,detail=True):
    F[tag]=(label,gbox(x,y,x+w,y+h)); rect(x,y,w,h)
    if detail: rect(x+0.7,y+0.7,w-1.4,h-1.4,'EQUIPMENT')
    text(tag,x+w/2,y+h/2+1.5,1.5); text(label,x+w/2,y+h/2-1.4,1.15)
def dyke(tag,x,y,w,h):
    DYK[tag]=gbox(x,y,x+w,y+h); rect(x,y,w,h,'DYKE'); rect(x+.65,y+.65,w-1.3,h-1.3,'DYKE')
    # access steps on south side, represented as an indicative assembly
    cx=x+w/2; rect(cx-1.7,y-2,3.4,4,'EQUIPMENT')
    for k in range(1,5): line((cx-1.7,y-2+k*.7),(cx+1.7,y-2+k*.7),'EQUIPMENT')
    text(tag,x+w/2,y+3,1.35)
def tank(tag,service,x,y,d,dy):
    T.append({'tag':tag,'service':service,'x_m':x+shift[0],'y_m':y+shift[1],'diameter_m':d,'dyke':dy}); r=d/2; circ(x,y,r); circ(x,y,r-.4,'EQUIPMENT'); line((x-r-1.4,y),(x+r+1.4,y),'CENTER'); line((x,y-r-1.4),(x,y+r+1.4),'CENTER'); circ(x,y,.55,'CENTER')
    # Generic nozzle and access stair, not a detailed mechanical design
    rect(x-.9,y-r-1.7,1.8,1.7,'EQUIPMENT'); line((x,y-r-1.7),(x,y-r-3),'PIPE-RACK');
    text(tag,x,y+3,1.65); text(service,x,y,1.3); text(f'%%c{d} m',x,y-3,1.3)
shift=(west[0],ms_y)
dyke('DYKE-MS',34,194,140,58)
for i,x in enumerate([60,105,150],1): tank(f'MS-{i:02d}','MS',x,223,24,'DYKE-MS')
shift=(mid[0],hsd_y)
dyke('DYKE-HSD',195,166,125,92)
for i,(x,y) in enumerate([(230,190),(285,190),(230,235),(285,235)],1): tank(f'HSD-{i:02d}','HSD',x,y,26,'DYKE-HSD')
shift=west
dyke('DYKE-ETH',44,125,42,40); dyke('DYKE-BD',124,125,42,40)
tank('ETH-01','ETHANOL',65,145,12,'DYKE-ETH'); tank('BD-01','BIODIESEL',145,145,12,'DYKE-BD')
facility('AD-01','ADMIN',35,83,37,20); facility('FS-01','FIRE STATION',88,83,27,20); facility('CR-01','CONTROL ROOM',128,83,35,20)
facility('ETP-01','OWS / ETP',35,110,26,9); facility('SS-01','SUBSTATION',88,110,24,12)
shift=mid
facility('PH-01','PRODUCT PUMP HOUSE',192,112,31,23,False)
for i in range(4):
    x=195+i*7; rect(x,114,4.8,4,'EQUIPMENT'); circ(x+1.4,116,1.1,'EQUIPMENT'); rect(x+2.7,115.1,1.5,1.8,'EQUIPMENT')
shift=(0,0)
facility('WH-01','WAREHOUSE',337,111,57,24)
# firewater complex
rect(340,180,55,77,'FACILITY'); F['FW-BLOCK']=('FIREWATER BLOCK',box(340,180,395,257)); text('FIREWATER BLOCK',367.5,252,1.5)
for i,y in enumerate([204,231],1):
    circ(355,y,8,'TANK'); circ(355,y,7.6,'EQUIPMENT'); text(f'FW-{i:02d}',355,y+1.2,1.4); text('%%c16 m',355,y-1.5,1.1)
facility('FWPH','FW PUMP HOUSE',369,192,23,19)
facility('UT-01','UTILITY',369,220,23,18)
# Truck gantry bays and parking
shift=mid
rect(235,93,85,45); rect(239,112,77,7,'EQUIPMENT'); text('TRUCK LOADING PLATFORM - 8 BAYS',277.5,115.5,1.3)
for i in range(8):
    x=241+i*9.2; rect(x,96,7.5,14,'EQUIPMENT'); rect(x+2,98,3.5,8,'EQUIPMENT'); rect(x+2.2,106.4,3.1,2.5,'EQUIPMENT'); text(f'B{i+1}',x+3.75,122,1.15)
text('TLG-01',277.5,131,1.65); F['TLG-01']=('TRUCK LOADING GANTRY',gbox(235,93,320,138))
shift=(0,0)
rect(337,82,57,23); F['PARKING']=('TRUCK PARKING',box(337,82,394,105)); text('TRUCK PARKING',365.5,103,1.35)
for i in range(9): rect(339+i*6,84,5,14,'EQUIPMENT')
# Railway tracks: conceptual tangent tracks, not rail design.
for y in [25,41]:
    for delta in [-.84,.84]: line((30,y+delta),(385,y+delta),'RAIL')
    for x in range(30,386,3): line((x,y-1.4),(x,y+1.4),'RAIL-SLEEPER')
    for i in range(12):
        x=48+i*25; rect(x,y-1.4,17,2.8,'EQUIPMENT'); rect(x+1,y-1.1,15,2.2,'EQUIPMENT')
    text('RAIL SPUR '+str(1 if y==25 else 2),205,y+3.2,1.25)
rect(39,48,345,12); text('RAIL LOADING / UNLOADING PLATFORM',211.5,54,1.6); F['RLG-01']=('RAIL PLATFORM',box(39,48,384,60))
# conceptual rack centerline + edges, routed separately from roads where possible
rack=[(174,188+ms_y),(190,188+ms_y),(190,139),(225,139),(225,61),(230,60)] if not swap else [(179,188),(155,188),(155,139),(59,139),(59,61),(64,60)]
for dx in [-.9,.9]: poly([(x+dx,y) for x,y in rack],'PIPE-RACK')
for x,y in rack: rect(x-1.2,y-1.2,2.4,2.4,'EQUIPMENT')
text('PIPE RACK',225 if not swap else 59,84,1.1,rot=90)
# Future plot
rx,ry,rX,rY=reserve_box.bounds
rect(rx,ry,rX-rx,rY-ry,'FUTURE'); text('OPTIONAL FUTURE RESERVE - USE / ACCESS HOLD',(rx+rX)/2,(ry+rY)/2,1.45)
# Normal traffic gates: separate physical boundary openings, clear widths and directional arrows.
for g in gates:
    a,b=g['opening_m']; x,y=420,(a[1]+b[1])/2
    for px,py in (a,b): rect(px-.45,py-.45,.9,.9,'GATE')
    direction=-1 if g['role']=='ENTRY' else 1
    end=(413+direction*3,y); start=(413-direction*3,y)
    line(start,end,'TRAFFIC'); line(end,(end[0]-direction*2,y+1.6),'TRAFFIC'); line(end,(end[0]-direction*2,y-1.6),'TRAFFIC')
    text(g['id']+' '+g['role'],414,y+6,1.35)
    gate_dim=dim(a,b,(426,y),90)
    g['width_dimension_handle']=gate_dim.dimension.dxf.handle
text('APPROACH',426,62,1.1); text('APPROACH',426,141,1.1)

# Native dimensions based on actual option geometry (no stale baseline coordinates).
dim((0,bottom),(420,40 if len(boundary)==6 else bottom),(0,bottom-7),0)
dim((0,bottom),(0,top),(-10,bottom),90)
for tag,geom in list(DYK.items())+[(k,F[k][1]) for k in ('TLG-01','PH-01','RLG-01')]:
    x,y,X,Y=geom.bounds
    dim((x,Y),(X,Y),(x,Y+4),0)
    if tag!='RLG-01': dim((x,y),(x,Y),(x-3,y),90)
for service in ('MS','HSD'):
    group=[t for t in T if t['service']==service]
    for i,t in enumerate(group):
        for u in group[i+1:]:
            x,y=t['x_m'],t['y_m']; X,Y=u['x_m'],u['y_m']; r=t['diameter_m']/2; R=u['diameter_m']/2
            if y==Y and not any(v['y_m']==y and min(x,X)<v['x_m']<max(x,X) for v in group):
                dim((x,y),(X,Y),(x,y+max(r,R)+3),0)
                dim((x+r,y),(X-R,Y),(x+r,y-r-2),0)
            elif x==X: dim((x,y),(X,Y),(x+r+3,y),90)
dim((30,25),(30,41),(25,25),90)
# Dimension every straight road link perpendicular to its centreline.
# Gate width dimensions serve also as approach width dimensions at the boundary.
road_width_dimensions=[]
road_edges=[LineString([(e.dxf.start.x/S,e.dxf.start.y/S),(e.dxf.end.x/S,e.dxf.end.y/S)]) for e in M.query('LINE[layer=="ROAD_EDGE"]')]
for na,nb in links:
    x1,y1=nodes[na]; x2,y2=nodes[nb]
    if nb in ('ENTRY','EXIT') or na in ('ENTRY','EXIT'):
        role=nb if nb in ('ENTRY','EXIT') else na
        g=next(g for g in gates if g['role']==role)
        a,b=g['opening_m']; handle=g['width_dimension_handle']; purpose='approach / gate clear width'
    else:
        x,y=(x1+x2)/2,(y1+y2)/2
        if y1==y2: a,b=(x,y-4),(x,y+4); angle=90
        else: a,b=(x-4,y),(x+4,y); angle=0
        # Compact arrows and text keep annotations legible within the road strip.
        d=M.add_linear_dim(base=q(a),p1=q(a),p2=q(b),angle=angle,override={**OV,'dimtxt':2.5*SCALE,'dimasz':2.0*SCALE,'dimexo':0,'dimexe':350,'dimgap':250},dxfattribs={'layer':'DIMENSION'}); d.render()
        handle=d.dimension.dxf.handle; purpose='internal road clear width'
    assert all(min(edge.distance(Point(pt)) for edge in road_edges)<1e-6 for pt in (a,b)), (na,nb,a,b)
    cross=LineString([a,b]); assert abs(cross.intersection(road).length-8)<1e-6
    road_width_dimensions.append({'link':[na,nb],'purpose':purpose,'endpoints_m':[a,b],'width_m':8,'dimension_handle':handle})
(OUT/'road_width_dimensions.json').write_text(json.dumps(road_width_dimensions,indent=2))
# native diameter dimensions outside small center labels, one representative per service
for t in T: diameter(t['x_m'],t['y_m'],t['diameter_m']/2,145)
# north arrow and scale in paper space, title block and tables
P.add_viewport(center=(470,475),size=(904,650),view_center_point=q((210,view_y)),view_height=325000,dxfattribs={'layer':'VIEWPORT','flags':16384})
# Sheet border and alphanumeric zones retained from sheet_template.
# plan label placed above viewport
ptext(f'OPTION {OPTION}  /  CONCEPTUAL MARKETING TERMINAL',25,814,5.5); ptext('PLAN 1:500  |  LOCAL GRID IN METRES',25,802,3.1)
# north at top right of plan viewport, outside site outline
pl((891,771),(891,795)); P.add_solid([(891,795),(887,785),(895,785),(895,785)],dxfattribs={'layer':'TITLE_BLOCK'}); ptext('N',891,799,3.8,'center'); ptext('ASSUMED NORTH',891,766,2.4,'center')
# scale bar 0 25 50 75 100 (50 mm each)
for i in range(4):
    pr(25+i*50,153,50,3)
    if i%2==0: P.add_solid([(25+i*50,153),(75+i*50,153),(25+i*50,156),(75+i*50,156)],dxfattribs={'layer':'TITLE_BLOCK'})
for i in range(5): ptext(str(i*25),25+i*50,148.5,2.8,'center')
ptext('m',231,149,2.8)
# right sidebar
X=932; W=242
pr(X,15,W,811)
def section(y,h,title,lines):
    pr(X,y,W,h); ptext(title,X+5,y+h-7,4.0); pl((X,y+h-12),(X+W,y+h-12))
    for i,s in enumerate(lines): ptext(s,X+5,y+h-20-i*6,2.9)
section(684,142,'GENERAL NOTES',[
'1. All model geometry is in millimetres; dimensions in metres.',
'2. A0 landscape paper space, viewport scale 1:500.',
'3. Site, tank diameters and facility sizes are assumed.',
'4. Tank count specified; capacities / heights / roofs HOLD.',
'5. Site origin and north are arbitrary, not survey coordinates.',
'6. One normal entry and one exit; external roads assumed.',
'7. Drafting references: Panchgram / SMT / Jogighopa.',
'8. Clearances are geometry measurements, not OISD approval.',
'9. Drawing is not for procurement, construction or licensing.',
'10. Road width 8 m.'])
section(550,134,'ENGINEERING HOLDS',[
'H01  Survey and plot boundaries / road interfaces',
'H02  Storage capacity, tank height, roof and product class',
'H03  Applicable OISD edition, clauses and minimum distances',
'H04  Dyke containment, freeboard, grading and drains',
'H05  Firewater demand and access / turning swept path',
'H06  Rail geometry, gauge, turnout and operating envelope',
'H07  Hazardous area, wind rose and emergency escape',
'H08  Utility, equipment and piping design basis',
'H09  Licensing, environmental and statutory approvals','H10  Gantry / parking access and pipe rack road crossings'])
pr(X,440,W,110); ptext('LEGEND / CAD LAYERS',X+5,542,4); pl((X,536),(X+W,536))
for i,(l,lab) in enumerate([('BOUNDARY','Physical boundary wall'),('LAND-LIMIT','Legal plot limit (concept)'),('FENCE','Fence'),('GREEN','Indicative green belt line'),('ROAD','Road edges'),('ROAD-CENTRE','Road centre line'),('RAIL','Rail line'),('DYKE','Dyke wall'),('TANK','Tank shell'),('PIPE-RACK','Pipe rack'),('FUTURE','Future zone'),('GRID','Coordinate grid (grey dot)')]):
    yy=529-i*7.5; P.add_line((X+6,yy),(X+34,yy),dxfattribs={'layer':lname(l),'ltscale':1}); ptext(lab,X+40,yy-1,3)
section(371,69,'SITE / LAND DATA',[f'Illustrative site area: {site.area:,.0f} sq m',f'Approx. {site.area/4046.8564224:.2f} acres', f'Maximum extents: 420 m x {top-bottom} m','Survey coordinates and land ownership: HOLD','Green belt, setbacks and license zoning: HOLD'])
section(304,67,'LAND LIMITS - LOCAL DATUM', [f'{chr(65+i)}-{chr(65+(i+1)%len(boundary))}: {math.dist(a,b):.2f} m' for i,(a,b) in enumerate(zip(boundary,boundary[1:]+boundary[:1]))]+['Survey coordinates / ownership: HOLD'])
section(235,69,'DESIGN STATUS',['Concept layout only; all facility sizes indicative.','Wind rose / key plan: HOLD - no approved source.','No compliance claim or approval implied.',f'Optional reserve: {reserve_box.area:,.0f} sq m; access HOLD.','Road widths dimensioned at all links; radii assumed.'])
# lower title / revision
pr(X,15,W,220)
for yy in [31,49,67,91,116,141,163,186,210]: pl((X,yy),(X+W,yy))
ptext(f'OPTION {OPTION}  |  LAYOUT STUDY REV 00',X+6,218,3.4); ptext('PREPARED: AI DRAFT   CHECKED: PENDING',X+6,199,3.2)
ptext('MARKETING TERMINAL',X+W/2,173,6,'center'); ptext('OVERALL PLOT PLAN',X+W/2,150,5.8,'center'); ptext('ENGINEERING DRAFT - NOT FOR CONSTRUCTION',X+W/2,126,3.6,'center'); ptext(f'DRAWING NO.  MT-PP-{OPTION}-001',X+6,100,4); ptext('SCALE 1:500   |   SHEET A0   |   01 OF 01',X+6,76,3.5); ptext('REVISION 00  |  CONCEPT / STUDY',X+6,56,3.5); ptext('MODEL UNIT: mm   DIMENSIONS: m',X+6,37,3.1); ptext('NO OWNER / EPC APPROVAL IMPLIED',X+6,20,3)
# tables in bottom strip
# compact table helper, left aligned columns

def table(x,y,width,title,headers,rows,cols,rh=8):
    h=12+rh*(len(rows)+1); pr(x,y,width,h); ptext(title,x+3,y+h-6.8,3.5); pl((x,y+h-12),(x+width,y+h-12)); top=y+h-12
    for i in range(len(rows)+1):
        yy=top-rh*(i+1); pl((x,yy),(x+width,yy)); vals=headers if i==0 else rows[i-1]; xx=x
        for s,w in zip(vals,cols): ptext(str(s),xx+2,yy+2.2,2.8 if i else 2.9); xx+=w
    xx=x
    for w in cols[:-1]: xx+=w; pl((xx,y),(xx,top))
rows=[[t['tag'],t['service'],f"{t['diameter_m']}",f"{t['x_m']}, {t['y_m']}",t['dyke'].replace('DYKE-','')] for t in T]
table(20,20,284,'PRODUCT TANK SCHEDULE - ASSUMED DIAMETERS',['TAG','SERVICE','DIA (m)','CENTRE E,N (m)','DYKE'],rows,[54,59,43,76,52],rh=10.4)
checks=[]
for a,b in [('MS-01','MS-02'),('MS-02','MS-03'),('HSD-01','HSD-02'),('HSD-01','HSD-03'),('MS-03','HSD-03'),('MS-01','ETH-01'),('ETH-01','BD-01')]:
    ta,tb=[next(t for t in T if t['tag']==k) for k in (a,b)]; dist=math.hypot(ta['x_m']-tb['x_m'],ta['y_m']-tb['y_m'])-(ta['diameter_m']+tb['diameter_m'])/2; checks.append((a,b,dist))
for t in T:
    checks.append((t['tag'],'BOUNDARY',site.boundary.distance(Point(t['x_m'],t['y_m']))-t['diameter_m']/2))
sel=checks[:7]+[min(checks[7:],key=lambda x:x[2])]
table(312,20,300,'SELECTED SHELL CLEARANCES - NO CODE LIMIT ASSIGNED',['FROM','TO','ACTUAL m','STATUS'],[[a,b,f'{d:.1f}','HOLD'] for a,b,d in sel],[85,86,66,63],rh=11.55)
fs=[['DYKE-MS','140 x 58'],['DYKE-HSD','125 x 92'],['DYKE-ETH / BD','42 x 40 each'],['TLG-01','85 x 45'],['PH-01','31 x 23'],['RLG-01','345 x 12'],['INTERNAL ROAD','8 wide'],['FW TANKS / GATES','2 x DIA 16 / 2 x 8 clear']]
table(620,20,304,'SELECTED FACILITY DIMENSIONS - ASSUMED',['FACILITY','SIZE (m)'],fs,[163,141],rh=11.55)
# Footprint collisions: compare surrounding physical footprints with sampled road surface.
collisions=[]
for tag,geom in [(k,v[1]) for k,v in F.items()]+list(DYK.items()):
    a=road.intersection(geom).area
    if a>1e-5: collisions.append({'object':tag,'overlap_m2':a})
network_qa['facility_footprint_collisions']=collisions
network_qa['facility_collision_status']='FAIL' if collisions else 'PASS'
network_qa['engineering_holds']=['Radii and width illustrative only; obtain approved design basis','Design vehicle swept path, drainage and emergency access not verified','Pipe rack overhead road crossing elevations and loading/parking access interfaces not established']
(OUT/'road_network_review.json').write_text(json.dumps(network_qa,indent=2))
(OUT/'road_junction_geometry.json').write_text(json.dumps(models,indent=2))
reg={'model_units':'mm','land_nodes':[{'id':chr(65+i),'xy_mm':q(p)} for i,p in enumerate(boundary)],'tanks':[dict(id=t['tag'],tag=t['tag'],status='NEW',service=t['service'],size=f"DIA {t['diameter_m']} m",farm=t['dyke'],source='Illustrative demo; diameter assumed') for t in T],'road_network':network_spec}
ref=reference_review(reg); (OUT/'reference_review.json').write_text(json.dumps(ref,indent=2)); assert ref['status']!='FAIL',ref
print('Road network',network_qa)
# Candidate study metrics: exclude nested firewater structures; represent rail track operating footprint separately.
physical={**DYK,**{k:v[1] for k,v in F.items() if k not in ('FWPH','UT-01')},'RAIL-TRACK-1':box(30,23.6,385,26.4),'RAIL-TRACK-2':box(30,39.6,385,42.4)}
assert all(site.covers(g) for g in physical.values())
assert all(site.covers(Point(t['x_m'],t['y_m']).buffer(t['diameter_m']/2)) for t in T)
assert sum(g.area for g in physical.values())-unary_union(list(physical.values())).area<1e-6
assert not collisions,collisions
road_inside=road.intersection(site)
assert reserve_box.intersection(road_inside).area<1e-6 and not any(reserve_box.intersection(g).area>1e-6 for g in physical.values())
# Developed footprint proxy: union of registered facilities and road surface, not gross paved area.
# Use small numerical tolerance when intersecting at plot boundary.
dev=unary_union([*physical.values(),road_inside]); polys=list(dev.geoms) if hasattr(dev,'geoms') else [dev]
# Candidate comparator accepts exterior polygons only. Decompose road polygons with holes by triangulation intersection if needed.
from shapely.ops import triangulate
def simple_polys(g):
    if g.geom_type=='Polygon':
        if not g.interiors: return [list(g.exterior.coords)]
        return [p for tri in triangulate(g) for p in simple_polys(tri.intersection(g))]
    if hasattr(g,'geoms'): return [p for x in g.geoms for p in simple_polys(x)]
    return []
# A road-inclusive developed envelope is represented by polygon union, with road holes preserved.
metric={'id':OPTION,'land_polygons':[boundary],'facility_polygons':{k:list(v.exterior.coords) for k,v in physical.items()},'developed_polygons':simple_polys(dev),'optional_reserve_polygons':[list(reserve_box.exterior.coords)],'road_area_m2':road_inside.area,'road_length_m':unary_union([LineString(p) for p in road_paths]).intersection(site).length,'pipe_rack_route_m':LineString(rack).length,'checks':{}}
(OUT/'candidate.json').write_text(json.dumps(metric,indent=2))
# audit and files
D.header['$INSBASE']=(0,0,0); D.set_modelspace_vport(340000,center=q((210,view_y)))
# set model viewport custom scale explicit by view height/height (322000/644=500)
fn=OUT/'marketing_terminal_A0.dxf'; install_drafting(D); apply_grid_profile(D,SCALE); D.saveas(fn); (OUT/'drafting_qa.json').write_text(json.dumps(drafting_audit(ezdxf.readfile(fn),SCALE),indent=2))
re=ezdxf.readfile(fn); audit=re.audit(); assert not audit.errors, audit.errors
assert len(T)==9 and len(M.query('DIMENSION'))>=20
for t in T:
    p=Point(t['x_m'],t['y_m']).buffer(t['diameter_m']/2); assert site.contains(p) and DYK[t['dyke']].contains(p)
for a,b,d in checks: assert d>=0
with (OUT/'clearance_review.csv').open('w',newline='') as f:
    w=csv.writer(f); w.writerow(['from','to','actual_shell_clearance_m','required_m','status']); w.writerows([[a,b,round(d,3),'','HOLD - rule not verified'] for a,b,d in checks])
(OUT/'model.json').write_text(json.dumps({'units':'m','boundary':boundary,'tanks':T,'assumptions':'Illustrative geometry, no regulatory validation; road widths and radii not approved', 'grid':{'pattern':GRID['linetype'],'rgb':GRID['rgb'],'lineweight_100th_mm':GRID['lineweight_100th_mm'],'model_linetype_scale':1},'option':OPTION,'scale':500,'road_paths_m':road_paths,'road_width_m':8,'road_nodes_m':nodes,'road_links':links,'road_width_dimensions':road_width_dimensions,'kerb_return_radius_m':6,'bend_center_radius_m':12,'road_network_qa':network_qa,'gates':gates,'access_review':access_review},indent=2))
(OUT/'access_review.json').write_text(json.dumps(access_review,indent=2))
print('Access review',access_review)
print('DXF audit errors',len(audit.errors),'fixes',len(audit.fixes),'dimensions',len(M.query('DIMENSION')),'model entities',len(M),'paper entities',len(P))
# V3 engineering safety preflight, directly from the same CAD model. All demo classes are provisional.
category_map={'AD-01':'admin','FS-01':'fire_station','CR-01':'control','ETP-01':'etp','SS-01':'substation','PH-01':'product_pump','WH-01':'warehouse','FWPH':'fw_pump','UT-01':'utility','TLG-01':'truck','PARKING':'parking','RLG-01':'wagon'}
semantic=[]
for t in T:
    semantic.append(dict(id=t['tag'],category='tank',category_confirmed=True,service=t['service'],petroleum_class={'MS':'A','HSD':'B','ETHANOL':'A'}.get(t['service']),classification_confirmed=False,dyke=t['dyke'],circle=[t['x_m'],t['y_m'],t['diameter_m']]))
for tag,category in category_map.items():
    f=dict(id=tag,category=category,category_confirmed=category not in ('admin','warehouse','wagon'),polygon=list(F[tag][1].exterior.coords))
    if category=='truck':f.update(handled_class='A',bay_centres=[[241+i*9.2+3.75+mid[0],103+mid[1]] for i in range(8)],category_confirmed=False)
    semantic.append(f)
for i,y in enumerate([204,231],1):semantic.append(dict(id=f'FW-{i:02d}',category='fw_tank',category_confirmed=True,circle=[355,y,16]))
for i,y in enumerate([25,41],1):semantic.append(dict(id=f'RAIL-{i}',category='rail_stabling',category_confirmed=False,polygon=list(box(30,y-1.4,385,y+1.4).exterior.coords)))
semantic.append(dict(id='BOUNDARY',category='boundary',category_confirmed=True,polygon=boundary))
engineering={'id':OPTION,'units':'m','basis':{'approved':False,'receipt_mode':None,'control_room_blast_resistant':None},'facilities':semantic,'dykes':[dict(id=k,polygon=list(v.exterior.coords)) for k,v in DYK.items()],'road_footprint':mapping(road),'road_width_m':8,'gates':gates}
(OUT/'engineering_model.json').write_text(json.dumps(engineering,indent=2))
eng_review=write_oisd_report(engineering,OUT)
print('OISD preflight:',eng_review['status'],eng_review['pair_counts'],eng_review['gate_counts'])
if args.screen_only: raise SystemExit(0)
# Render actual paperspace from DXF; do not synthesize separate drawing.
prepare_grid_export(re,SCALE);backend=pymupdf.PyMuPdfBackend(); cfg=config.Configuration(background_policy=config.BackgroundPolicy.WHITE,color_policy=config.ColorPolicy.COLOR, lineweight_scaling=1)
# ezdxf 1.4.4 PyMuPDF pipeline processes viewport lines in paper coordinates;
# its viewport linetype multiplier otherwise expands paper-mm dashes 500x.
from ezdxf.addons.drawing.pipeline import RenderPipeline2d
original_vp_scale=RenderPipeline2d.get_vp_ltype_scale
try:
    RenderPipeline2d.get_vp_ltype_scale=lambda self:1.0
    Frontend(RenderContext(re),backend,config=cfg).draw_layout(re.layouts.get(P.name),finalize=True)
finally:
    RenderPipeline2d.get_vp_ltype_scale=original_vp_scale
page=layout.Page(1189,841,layout.Units.mm,margins=layout.Margins.all(0)); settings=layout.Settings(fit_page=False,scale=1,output_layers=True)
rb=BoundingBox2d([(0,0),(1189,841)])
(OUT/'marketing_terminal_A0.pdf').write_bytes(backend.get_pdf_bytes(page,settings=settings,render_box=rb))
import fitz
with fitz.open(OUT/'marketing_terminal_A0.pdf') as pdf:
    pdf[0].get_pixmap(dpi=100,alpha=False).save(OUT/'marketing_terminal_preview.png')
print('Rendered paper space')
