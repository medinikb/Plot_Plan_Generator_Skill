from grid_profile import apply as apply_grid_profile, prepare_export as prepare_grid_export, audit as audit_grid_profile, pdf_audit as audit_grid_pdf
from drafting_profile import install as install_drafting, text_attrs, audit as drafting_audit
import json, pathlib, sys, math
import ezdxf, fitz
from ezdxf.addons.drawing import Frontend, RenderContext, config, layout, pymupdf
from ezdxf.addons.drawing.pipeline import RenderPipeline2d
from ezdxf.math import BoundingBox2d
from ezdxf.enums import TextEntityAlignment
from collections import Counter
P={
 'PLOT_BOUNDARY':('#982B35',None),'BOUNDARY_WALL':('#982B35',None),'BOUNDARY_FENCE':('#982B35',None),
 'ROAD_EDGE':('#455564',None),'ROAD_CENTER':('#87929D',None),'GATE':('#455564',None),'FLOW_ARROW':('#455564',None),
 'TANK_MS':('#1957A6',None),'TANK_HSD':('#A64A17',None),'TANK_ETHANOL':('#7942A5',None),'TANK_BIODIESEL':('#287343',None),
 'DYKE_WALL':('#683D2D',None),'PUMP_HOUSE':('#007D80',None),'FIREWATER':('#007BAA',None),'UTILITY_BLOCK':('#344B80',None),
 'BUILDING':('#4A6840',None),'ROAD_GANTRY':('#A02E67',None),'RAIL_GANTRY':('#66576D',None),'RAIL':('#66576D',None),'RAIL_SLEEPER':('#66576D',None),'PIPE_RACK':('#8B4737',None),'FUTURE':('#777777',None),'GREEN_BELT':('#557D51',None), 'GRID':('#A0A0A0',None)}
def rgb(s):return tuple(bytes.fromhex(s[1:]))
def run(src,dst):
 dst.mkdir(parents=True,exist_ok=True); doc=ezdxf.readfile(src/'marketing_terminal_A0.dxf'); m=doc.modelspace(); p=doc.layouts.get('A0-OVERALL-PLOT-PLAN'); model=json.loads((src/'model.json').read_text()); orig=list(m); before=Counter(e.dxftype() for e in orig)
 for name,(col,fill) in P.items():
  if name not in doc.layers: doc.layers.new(name,dxfattribs={'color':7,'lineweight':50 if name.startswith('TANK') else 35})
  l=doc.layers.get(name); l.rgb=rgb(col)
  if name in ('PLOT_BOUNDARY','BOUNDARY_WALL'):l.dxf.lineweight=70
  if name=='ROAD_EDGE':l.dxf.lineweight=50
  if name.startswith('TANK_') or name=='DYKE_WALL':l.dxf.lineweight=50
  if name in ('PUMP_HOUSE','FIREWATER','UTILITY_BLOCK','BUILDING','ROAD_GANTRY','RAIL_GANTRY'):l.dxf.lineweight=35
 doc.layers.get('EQUIPMENT').dxf.lineweight=25
 tags={e.dxf.text:tuple(e.dxf.insert)[:2] for e in m.query('TEXT')}
 # center-aligned text uses alignment point when present
 for e in m.query('TEXT'):
  if e.dxf.hasattr('align_point'):tags[e.dxf.text]=tuple(e.dxf.align_point)[:2]
 def category(e):
  if e.dxf.layer=='TANK_OUTLINE' and e.dxftype()=='CIRCLE':
   x,y=e.dxf.center.x/1000,e.dxf.center.y/1000
   t=next((t for t in model['tanks'] if math.hypot(t['x_m']-x,t['y_m']-y)<1e-6),None)
   return 'TANK_'+t['service'] if t else 'FIREWATER'
  if e.dxf.layer=='BUILDING' and e.dxftype()=='LWPOLYLINE' and e.closed:
   pts=list(e.get_points('xy')); x,y=min(a for a,b in pts),min(b for a,b in pts); X,Y=max(a for a,b in pts),max(b for a,b in pts)
   for tag,layer in [('PH-01','PUMP_HOUSE'),('FWPH','PUMP_HOUSE'),('UT-01','UTILITY_BLOCK'),('SS-01','UTILITY_BLOCK'),('ETP-01','UTILITY_BLOCK'),('FS-01','FIREWATER'),('TLG-01','ROAD_GANTRY'),('RAIL LOADING / UNLOADING PLATFORM','RAIL_GANTRY'),('FIREWATER BLOCK','FIREWATER'),('TRUCK PARKING','ROAD_GANTRY')]:
    if tag in tags and x<=tags[tag][0]<=X and y<=tags[tag][1]<=Y:
     if (X-x)>50000 and (Y-y)>50000 and tag!='FIREWATER BLOCK':continue
     return layer
   return 'BUILDING'
  return e.dxf.layer
 # Outline-only: classify existing geometry; never add area hatches or fills.
 for e in orig:
  cat=category(e)
  if cat!=e.dxf.layer:e.dxf.layer=cat
 assert not m.query('HATCH MPOLYGON SOLID TRACE'), 'Unexpected filled model geometry; review before release.'
 # Replace original paper-space legend items in same panel with full category list.
 for e in list(p):
  if e.dxftype()=='TEXT' and 440<e.dxf.insert.y<534 and e.dxf.insert.x>932:p.delete_entity(e)
  elif e.dxftype()=='LINE' and 440<e.dxf.start.y<534 and 440<e.dxf.end.y<534 and min(e.dxf.start.x,e.dxf.end.x)>932:p.delete_entity(e)
 items=[('BOUNDARY_WALL','Boundary wall / plot limit'),('ROAD_EDGE','Road edges'),('TANK_MS','MS tanks'),('TANK_HSD','HSD tanks'),('TANK_ETHANOL','Ethanol tanks'),('TANK_BIODIESEL','Biodiesel tanks'),('DYKE_WALL','Dyke walls'),('PUMP_HOUSE','Pump houses'),('FIREWATER','Firewater / fire station'),('UTILITY_BLOCK','Utility blocks'),('BUILDING','Buildings / warehouse'),('ROAD_GANTRY','Truck gantry / parking'),('RAIL','Rail infrastructure'),('PIPE_RACK','Pipe racks'),('GREEN_BELT','Green belt'),('FUTURE','Future reserve'),('GRID','Coordinate grid (grey dots)')]
 for i,(cat,label) in enumerate(items):
  y=530-i*5.1;p.add_line((938,y),(962,y),dxfattribs={'layer':cat}); t=p.add_text(label,dxfattribs={'layer':'SHEET_NOTE',**text_attrs('secondary')});t.set_placement((968,y-0.9))
 for e in p.query('TEXT'):
  if 'LAYOUT STUDY REV 00' in e.dxf.text:e.dxf.text=e.dxf.text.replace('LAYOUT STUDY REV 00','OUTLINE STUDY REV 02')
  if 'REVISION 00  |' in e.dxf.text:e.dxf.text=e.dxf.text.replace('REVISION 00','REVISION 02')
  if 'LEGEND / CAD LAYERS'==e.dxf.text:e.dxf.text='COLOUR LEGEND / CAD LAYERS'
 out=dst/'marketing_terminal_A0_colour.dxf';install_drafting(doc); apply_grid_profile(doc,500); doc.saveas(out); (dst/'drafting_qa.json').write_text(json.dumps(drafting_audit(ezdxf.readfile(out),500),indent=2)); re=ezdxf.readfile(out);audit=re.audit();assert not audit.errors
 after=Counter(e.dxftype() for e in re.modelspace() );assert after==before,(after,before)
 prepare_grid_export(re,500); backend=pymupdf.PyMuPdfBackend();cfg=config.Configuration(background_policy=config.BackgroundPolicy.WHITE,color_policy=config.ColorPolicy.COLOR,lineweight_scaling=1)
 old=RenderPipeline2d.get_vp_ltype_scale
 try:
  RenderPipeline2d.get_vp_ltype_scale=lambda self:1.0
  Frontend(RenderContext(re),backend,config=cfg).draw_layout(re.layouts.get(p.name),finalize=True)
 finally:RenderPipeline2d.get_vp_ltype_scale=old
 page=layout.Page(1189,841,layout.Units.mm,margins=layout.Margins.all(0));settings=layout.Settings(fit_page=False,scale=1,output_layers=True)
 pdf=dst/'marketing_terminal_A0_colour.pdf';pdf.write_bytes(backend.get_pdf_bytes(page,settings=settings,render_box=BoundingBox2d([(0,0),(1189,841)])))
 with fitz.open(pdf) as f:f[0].get_pixmap(dpi=100,alpha=False).save(dst/'marketing_terminal_colour.png')
 print(src.name,'audit errors',len(audit.errors),'native dimensions',before['DIMENSION'],'hatches',0,'model type counts unchanged',flush=True)
 return {'option':src.name,'audit_errors':len(audit.errors),'native_dimensions':before['DIMENSION'],'added_hatches':0,'outline_only':True,'original_entity_type_counts_preserved':True}
if __name__=='__main__':
 root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);res=[run(root/a,out/a) for a in 'ABC'];(out/'colour_review.json').write_text(json.dumps(res,indent=2));(out/'colour_palette.json').write_text(json.dumps(P,indent=2))
