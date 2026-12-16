"""Generate a native DXF drafting sample, not a terminal layout."""
import argparse,json
from grid_profile import apply as apply_grid_profile
from pathlib import Path
import ezdxf
from sheet_template import build
from drafting_profile import add_text,dimension_overrides,install,audit,PROFILE
from apply_colour import P,rgb

def generate(path,scale=800):
    doc=build(scale);m=doc.modelspace();p=doc.layouts.get('A0_SMT_PROFILE')
    for e in list(p):
        if e.dxf.layer not in ('DRAWING_BORDER','SHEET_ZONE') and not (e.dxftype()=='VIEWPORT' and e.dxf.id==1):p.delete_entity(e)
    for name,(c,_) in P.items():
        if name not in doc.layers:doc.layers.new(name)
        doc.layers.get(name).rgb=rgb(c)
    install(doc)
    q=lambda x,y:(x*1000,y*1000)
    def line(a,b,l):m.add_line(q(*a),q(*b),dxfattribs={'layer':l})
    def rect(x,y,w,h,l):m.add_lwpolyline([q(x,y),q(x+w,y),q(x+w,y+h),q(x,y+h)],close=True,dxfattribs={'layer':l})
    def t(s,x,y,role='tag'):add_text(m,s,q(x,y),role,scale,center=True)
    for x in range(0,201,50):line((x,0),(x,140),'GRID')
    for y in range(0,141,50):line((0,y),(200,y),'GRID')
    rect(0,0,200,140,'PLOT_BOUNDARY');rect(20,50,75,75,'DYKE_WALL');m.add_circle(q(57.5,87.5),12000,dxfattribs={'layer':'TANK_MS'})
    line((43,87.5),(72,87.5),'EQUIPMENT_CENTER');line((57.5,73),(57.5,102),'EQUIPMENT_CENTER');t('MS-01',57.5,111);t('DIA 24 m',57.5,64,'secondary')
    line((105,10),(105,130),'ROAD_EDGE');line((113,10),(113,130),'ROAD_EDGE');line((109,10),(109,130),'ROAD_CENTER');t('ROAD',109,5,'secondary')
    rect(133,63,47,34,'PUMP_HOUSE');t('PUMP HOUSE',156.5,85);t('PH-01',156.5,74,'secondary');rect(133,110,47,18,'UTILITY_BLOCK');t('UTILITY',156.5,119)
    o=m.add_linear_dim(base=q(105,40),p1=q(105,40),p2=q(113,40),angle=0,override={'dimlfac':.001,'dimpost':'<> m',**dimension_overrides(doc,scale)},dxfattribs={'layer':'DIMENSION'});o.render()
    p.add_viewport(center=(470,470),size=(900,650),view_center_point=q(100,70),view_height=650*scale,dxfattribs={'layer':'VIEWPORT','flags':16384})
    add_text(p,'CAD DRAFTING SPECIMEN | V3.5.0',(30,810),'title',layer='SHEET_NOTE');add_text(p,'Illustrative geometry only - not an engineering layout',(30,795),'note',layer='SHEET_NOTE')
    add_text(p,'LINEWEIGHT HIERARCHY',(945,750),'heading',layer='SHEET_NOTE')
    for i,(l,n) in enumerate([('PLOT_BOUNDARY','Plot boundary'),('TANK_MS','Tank shell'),('ROAD_EDGE','Road edge'),('BUILDING','Building'),('EQUIPMENT','Internal detail'),('DIMENSION','Dimension'),('GRID','Grid')]):
        y=730-i*19;p.add_line((945,y),(980,y),dxfattribs={'layer':l});add_text(p,f'{n}: {PROFILE["weights"][l]/100:.2f} mm',(987,y-1),'note',layer='SHEET_NOTE')
    add_text(p,'TEXT HIERARCHY',(945,570),'heading',layer='SHEET_NOTE')
    for i,(role,s) in enumerate([('title','Drawing title'),('heading','Section heading'),('tag','Facility tag'),('note','General note'),('secondary','Schedule / grid label')]):add_text(p,s,(945,550-i*22),role,layer='SHEET_NOTE')
    add_text(p,f'A0 | 1:{scale} | model mm | dimensions m',(30,30),'note',layer='SHEET_NOTE')
    doc.layouts.set_active_layout(p.name);apply_grid_profile(doc,scale);doc.saveas(path);re=ezdxf.readfile(path);a=re.audit();assert not a.errors and not a.fixes
    report=audit(re,scale);report['dxf_database_errors']=len(a.errors);report['dimension_measurement_mm']=list(re.modelspace().query('DIMENSION'))[0].get_measurement();path.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--scale',type=int,default=800);a=p.parse_args();print(generate(a.out,a.scale))
