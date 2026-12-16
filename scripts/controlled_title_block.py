"""A0 right-hand document-control column, native CAD, paper mm.
Adapted independently from the supplied P&ID sheet composition; no process geometry copied.
"""
import re
from ezdxf import bbox
from ezdxf.enums import TextEntityAlignment as Align
from schedule_layout import text_box, inside, FRAME
from drafting_profile import text_attrs

X0,X1=940.,1170.
Y0,Y1=20.,813.
# Bottom-up contiguous panel limits, in paper mm. Plan and lower schedules remain unchanged.
BANDS={'title':(20,145),'revision':(145,200),'references':(200,248),'legend':(248,404),'notes':(404,565),'land':(565,651),'screening':(651,813)}
LEGEND=[('PLOT_BOUNDARY','Land / boundary wall'),('ROAD_EDGE','Road edge'),('TANK_MS','MS tank'),('TANK_HSD','HSD tank'),('TANK_ETHANOL','Ethanol tank'),('TANK_BIODIESEL','Biodiesel tank'),('DYKE_WALL','Dyke wall / indicative firewall'),('PUMP_HOUSE','Product pump'),('FIREWATER','Firewater'),('UTILITY_BLOCK','Utilities / ETP / electrical'),('BUILDING','Buildings / parking'),('ROAD_GANTRY','Road loading gantry'),('RAIL','Railway'),('GRID','Dotted grid')]

def draw(space, *, project, unit, title_lines, drawing_no, revision, sheet, scale, date, description, screening, notes, land, references, owner='OWNER HOLD', status='ENGINEERING DRAFT', by='', chk='', app='', legend=LEGEND):
    """Draw in reserved right column. Fail on overflow, no truncation or reduced fonts.
    Real project metadata is supplied by caller; unknown IDs / approvals remain HOLD or blank.
    """
    if not inside((X0,Y0,X1,Y1),FRAME,3,3):raise ValueError('Outside drawing frame')
    if len(title_lines) not in (1,2):raise ValueError('Provide one or two title lines')
    if len(references)>3 or len(legend)>14:raise ValueError('Increase single-sheet panel or paper size for additional references / legend')
    created=[]; cells=[]
    def line(a,b,layer='TITLE_BLOCK'):
        created.append(space.add_line(a,b,dxfattribs={'layer':layer}))
    def cell(s,r,role='secondary',center=False):
        if not str(s):return
        l,b,R,t=r; e=space.add_text(str(s),dxfattribs={**text_attrs(role),'layer':'SHEET_NOTE'});created.append(e)
        e.set_placement(((l+R)/2 if center else l+3,(b+t)/2),align=Align.MIDDLE_CENTER if center else Align.MIDDLE_LEFT)
        a,B,c,D=text_box(e);e.translate((l+R-a-c)/2 if center else l+3-a,(b+t-B-D)/2,0)
        bb=text_box(e)
        if not inside(bb,r,3,1):raise ValueError(f'Title column overflow: {s!s} in {r}; expand cell or increase single-sheet paper size')
        cells.append({'text':str(s),'handle':e.dxf.handle,'cell':list(r),'bounds':list(bb)})
    def horizontal(y):line((X0,y),(X1,y))
    def section(name,label,rows,step=8):
        b,t=BANDS[name];horizontal(t-12);cell(label,(X0,t-12,X1,t),'heading',True)
        top=t-13
        if len(rows)*step>top-b-1:raise ValueError(f'{name} overflow; enlarge single-sheet panel or paper size')
        for i,s in enumerate(rows):cell(s,(X0,top-(i+1)*step,X1,top-i*step),'note')
    try:
        # One shared perimeter and shared horizontal rules, no doubled strokes.
        line((X0,Y0),(X0,Y1));line((X1,Y0),(X1,Y1));horizontal(Y0)
        for b,t in BANDS.values():horizontal(t)
        section('screening','ENGINEERING SCREENING',screening,9)
        section('land','LAND AND ROADS',land,8)
        section('notes','GENERAL NOTES / HOLDS',notes,8)
        b,t=BANDS['legend'];horizontal(t-12);cell('LEGEND',(X0,t-12,X1,t),'heading',True)
        for i,(layer,label) in enumerate(legend):
            yy=t-17-i*9.5
            line((X0+6,yy),(X0+36,yy),layer);cell(label,(X0+42,yy-4.5,X1,yy+4.5),'note')
        b,t=BANDS['references'];horizontal(t-11);cell('REFERENCE DRAWINGS',(X0,t-11,X1,t),'heading',True)
        mid=X0+143;cell('TITLE',(X0,t-20,mid,t-11));cell('DRAWING NO.',(mid,t-20,X1,t-11))
        for i,(label,num) in enumerate(references):
            high=t-20-i*8;cell(label,(X0,high-8,mid,high),'note');cell(num,(mid,high-8,X1,high),'secondary')
        # Revision table: header at bottom as in reference, latest above it, three empty rows.
        b,t=BANDS['revision'];edges=[X0,X0+18,X0+55,X0+166,X0+188,X0+210,X1];rh=11
        for i in range(1,5):horizontal(b+i*rh)
        for x in edges[1:-1]:line((x,b),(x,t))
        for i,(lab,val) in enumerate(zip(('REV','DATE','DESCRIPTION','BY','CHK','APP'),(revision,date,description,by,chk,app))):
            cell(lab,(edges[i],b,edges[i+1],b+rh),center=i!=2)
            cell(val,(edges[i],b+rh,edges[i+1],b+2*rh),center=i!=2)
        # Title block, from bottom: identifiers; main drawing title; owner/status/project/unit.
        b,t=BANDS['title'];r1=b+28;r2=b+74;horizontal(r1);horizontal(r2)
        edges=[X0,X0+112,X0+142,X0+184,X1]
        for x in edges[1:-1]:line((x,b),(x,r1))
        for i,(lab,val) in enumerate(zip(('DWG NO.','REV','SHEET','SCALE'),(drawing_no,revision,sheet,scale))):
            cell(lab,(edges[i],r1-10,edges[i+1],r1),'secondary');cell(val,(edges[i],b,edges[i+1],r1-10),'tag',i!=0)
        cell('DRAWING TITLE',(X0,r2-10,X1,r2))
        usable=r2-10-r1
        for i,s in enumerate(title_lines):
            high=r2-10-i*usable/len(title_lines);cell(s,(X0,high-usable/len(title_lines),X1,high),'title',True)
        split=X0+74;line((split,r2),(split,t));cell(owner,(X0,r2,split,t),'heading',True)
        cell(status,(split,t-17,X1,t),'heading',True)
        cell('PROJECT: '+project,(split,r2+16,X1,t-17),'note')
        cell('UNIT: '+unit,(split,r2,X1,r2+16),'note')
    except Exception:
        for e in created:space.delete_entity(e)
        raise
    return {'bounds':[X0,Y0,X1,Y1],'bands':BANDS,'cells':cells,'drawing_no':drawing_no,'revision':revision,'scale':scale}

def replace_demo_column(doc,option,scale,revision='01',date='2026-12-07',version='V3.9',description='Title block / sheet formatting'):
    """Upgrade the existing V3.8 study sheet only; preserve model and left sheet.
    Read the existing values rather than recalculate engineering information.
    """
    space=doc.layouts.get('A0_SMT_PROFILE'); selected=[]; texts=[]
    for e in space:
        if e.dxftype() not in ('TEXT','LINE','LWPOLYLINE'):continue
        if e.dxf.layer in ('DRAWING_BORDER','SHEET_ZONE'):continue
        bb=bbox.extents([e],fast=False)
        if bb.has_data and bb.extmin.x>=939.99 and bb.extmax.x<=1172.01:
            selected.append(e)
            if e.dxftype()=='TEXT':texts.append((e.dxf.insert.y,e.dxf.text))
    def rows(lo,hi):return [s for y,s in sorted(texts,reverse=True) if lo<=y<=hi]
    screening=rows(719,793);notes=rows(585,643);land=rows(299,341);review=rows(84,126)
    number=next((re.match(r'NUMBER: (.*?) \| REV',s).group(1) for _,s in texts if re.match(r'NUMBER: (.*?) \| REV',s)),None)
    if not(number and len(screening)==10 and len(notes)==8 and len(land)==6 and len(review)==6):raise ValueError('Unrecognized source sheet; use draw() with canonical metadata')
    for e in selected:space.delete_entity(e)
    for e in space.query('TEXT'):
        if 'MARKETING TERMINAL | V3.' in e.dxf.text:e.dxf.text=re.sub(r'V\d+\.\d+',version,e.dxf.text)
    report=draw(space,project='MARKETING TERMINAL',unit='MARKETING TERMINAL',title_lines=['OVERALL PLOT PLAN (CONCEPTUAL)',f'OPTION {option}'],drawing_no=number,revision=revision,sheet='1 of 1',scale=f'1:{scale}',date=date,description=description,screening=screening,notes=notes+review+['Model mm; dimensions displayed in metres.','OISD-244 rules; 118 fallback conditional.'],land=land,references=[('STUDY GEOMETRY / MODEL','HOLD'),('PANCHGRAM / SMT / JOGIGHOPA','HOLD')])
    return report
