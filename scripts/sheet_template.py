#!/usr/bin/env python3
"""Editable A0 scaffold only; no project geometry, approval or finished plot."""
import argparse,json
from pathlib import Path
import ezdxf
from ezdxf.enums import TextEntityAlignment
from drafting_profile import install, text_attrs, legacy_role
ROOT=Path(__file__).resolve().parents[1]

def build(scale=1500):
    cfg=json.loads((ROOT/'references/CAD_STANDARD.json').read_text())
    if scale not in cfg['scale_denominators']: raise ValueError('Unsupported scale; set approved scale in config')
    doc=ezdxf.new('R2013');doc.units=4
    for key,value in cfg['system_variables'].items():
        if key!='$MSLTSCALE':doc.header[key]=value  # application setting; not a supported DXF header variable
    for name,pat in cfg['linetype_patterns_paper_mm'].items():doc.linetypes.new(name,dxfattribs={'description':name,'pattern':[sum(abs(x) for x in pat),*pat]})
    for name,s in cfg['layers'].items():
        layer=doc.layers.new(name,dxfattribs={'color':s['aci'],'linetype':s['linetype'],'lineweight':s['lineweight_100th_mm'],'plot':int(s.get('plot',True))})
        if 'rgb' in s:layer.rgb=tuple(s['rgb'])
    install(doc)
    d=cfg['dimension_paper_mm'];doc.dimstyles.new('PP_METRES',dxfattribs={'dimlfac':0.001,'dimdsep':46,'dimdec':cfg['display_units']['decimal_places'],'dimtxt':d['text_height'],'dimasz':d['arrow_size'],'dimexo':d['extension_gap'],'dimexe':d['extension_overshoot'],'dimgap':d['text_gap'],'dimscale':scale,'dimtxsty':'PP_REGULAR','dimlwd':18,'dimlwe':13})
    layout=doc.layouts.new('A0_SMT_PROFILE');layout.page_setup(size=tuple(cfg['sheet_mm']),margins=(0,0,0,0),units='mm')
    profile=cfg['sheet_profile'];x0,y0,x1,y1=profile['frame_mm']
    def rect(b,layer):
        a,b0,c,d0=b;layout.add_lwpolyline([(a,b0),(c,b0),(c,d0),(a,d0)],close=True,dxfattribs={'layer':layer})
    def txt(s,x,y,h=3.5,layer='SHEET_NOTE',center=False):
        e=layout.add_text(s,dxfattribs={**text_attrs(legacy_role(h,layer)), 'layer':layer});e.set_placement((x,y),align=TextEntityAlignment.MIDDLE_CENTER if center else TextEntityAlignment.LEFT)
    rect((x0,y0,x1,y1),'DRAWING_BORDER');rect((x0+5,y0+5,x1-5,y1-5),'SHEET_ZONE')
    for i in range(profile['zone_columns']):
        x=x0+(i+.5)*(x1-x0)/profile['zone_columns'];txt(chr(65+i),x,y1-2.1,2.5,'SHEET_ZONE',True);txt(chr(65+i),x,y0+2.9,2.5,'SHEET_ZONE',True)
        if i: 
            xx=x0+i*(x1-x0)/profile['zone_columns'];layout.add_line((xx,y0),(xx,y0+5),dxfattribs={'layer':'SHEET_ZONE'});layout.add_line((xx,y1-5),(xx,y1),dxfattribs={'layer':'SHEET_ZONE'})
    for i in range(profile['zone_rows']):
        y=y0+(i+.5)*(y1-y0)/profile['zone_rows'];txt(str(i+1),x0+2.5,y,2.5,'SHEET_ZONE',True);txt(str(i+1),x1-2.5,y,2.5,'SHEET_ZONE',True)
        if i:
            yy=y0+i*(y1-y0)/profile['zone_rows'];layout.add_line((x0,yy),(x0+5,yy),dxfattribs={'layer':'SHEET_ZONE'});layout.add_line((x1-5,yy),(x1,yy),dxfattribs={'layer':'SHEET_ZONE'})
    labels={'notes':'GENERAL NOTES','area_chart':'AREA CHART','legend':'LEGEND','key_plan':'KEY PLAN','revision_title':'REVISION / TITLE BLOCK','building_register':'BUILDINGS / SHEDS','land_limits':'DETAIL OF LAND LIMIT','tank_schedule':'SCHEDULE OF PRODUCT TANKS'}
    for name,b in profile['panels_mm'].items():
        if name=='plan':continue
        rect(b,'TITLE_BLOCK' if name=='revision_title' else 'SCHEDULE');txt(labels[name],b[0]+4,b[3]-8,3.5);txt('Verify project symbol convention' if name=='legend' else 'TBD - populate approved data',b[0]+4,b[3]-15,2.5)
    # Schematic paper-space legend blocks only; not physical model footprints.
    symbols=['BOUNDARY WALL','ROAD','BARBED WIRE FENCE','GATE','PIPE RACK','PIPE TRACK','STORAGE TANK','DYKE WALL','FUTURE TANK','RAIL TRACK']
    for i,label in enumerate(symbols):
        name='PP_LEGEND_'+label.replace(' ','_'); bl=doc.blocks.new(name)
        def line(a,b,layer='0'):bl.add_line(a,b,dxfattribs={'layer':layer})
        if label in ('BOUNDARY WALL','DYKE WALL'):
            line((0,-2),(42,-2));line((0,2),(42,2))
            for x in range(0,42,4):line((x,-2),(x+3,2))
        elif label in ('ROAD','RAIL TRACK','PIPE RACK','PIPE TRACK'):
            line((0,-4),(42,-4));line((0,4),(42,4))
            if label=='ROAD':
                for x in (0,14,28):line((x,0),(x+8,0));line((x+10,0),(x+11,0))
            elif label=='RAIL TRACK':
                for x in range(0,43,6):line((x,-6),(x,6))
            else:
                for x in range(0,36,9):
                    line((x,-4),(x+9,4))
                    if label=='PIPE RACK':line((x,-4),(x,4))
        elif label=='BARBED WIRE FENCE':
            line((0,0),(42,0))
            for x in range(4,42,10):line((x-2,-2),(x+2,2));line((x-2,2),(x+2,-2))
        elif label=='GATE':
            for x in (0,42):bl.add_lwpolyline([(x-2,-3),(x+2,-3),(x+2,3),(x-2,3)],close=True)
            line((2,0),(21,5));line((40,0),(21,5))
        else:
            bl.add_circle((21,0),7,dxfattribs={'linetype':'PP_DASH' if label=='FUTURE TANK' else 'CONTINUOUS'})
            line((11,0),(31,0));line((21,-10),(21,10))
        y=555-i*21
        layout.add_blockref(name,(1000,y),dxfattribs={'layer':'KEY_PLAN'});txt(label,1051,y-1,2.5)
    a,b,c,d=profile['panels_mm']['plan']; vp=layout.add_viewport(center=((a+c)/2,(b+d)/2),size=(c-a-4,d-b-4),view_center_point=(0,0),view_height=(d-b-4)*scale,dxfattribs={'layer':'VIEWPORT'});vp.dxf.flags|=16384
    txt('ENGINEERING DRAFT - TEMPLATE ONLY - NOT FOR CONSTRUCTION',30,810,4);txt('PLAN VIEWPORT: populate geometry and confirm centre / scale',30,800,3)
    txt('Scale candidate 1:'+str(scale)+' | A0 | model mm | display m',999,27,3)
    txt('Project / Drawing / Rev / Sheet: TBD',999,20,3)
    return doc

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--scale',type=int,default=1500);a=p.parse_args();doc=build(a.scale);audit=doc.audit()
    if audit.errors or audit.fixes:raise SystemExit('Scaffold audit failed')
    doc.saveas(a.output);print('Saved editable A0 scaffold; no final plot or project geometry verified')
if __name__=='__main__':main()
