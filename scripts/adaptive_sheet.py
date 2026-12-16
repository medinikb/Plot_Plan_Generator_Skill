"""Single-sheet template recommendation and V4 terminal export. No split fallback.
New projects must supply envelopes for ALL mandatory information.
"""
import math,json,argparse
from pathlib import Path
from ezdxf import bbox
from ezdxf.enums import TextEntityAlignment as Align
from drafting_profile import text_attrs,audit
from grid_profile import prepare_export,pdf_audit
SIZES={'A3':(420,297),'A2':(594,420),'A1':(841,594),'A0':(1189,841)}
SCALES=(100,200,250,500,800,1000,1250,1500,2000,2500,5000)

def recommend(width_mm,height_mm,scale,*,panel,legend,header=34,margin=20,pad=4,sheet='AUTO',orientation='AUTO',allow_continuation=False):
    """Rank single-sheet candidates using complete reserved information envelopes.
    A recommendation is provisional until native sheet assembly and audit.
    """
    if allow_continuation:raise ValueError('Continuation sheets prohibited by V4.2 single-sheet policy')
    vals=(width_mm,height_mm,scale,*panel,*legend,header,margin,pad)
    if not all(math.isfinite(v) and v>0 for v in vals):raise ValueError('Positive finite geometry, scale and panel dimensions required')
    if sheet not in ('AUTO',*SIZES) or orientation not in ('AUTO','LANDSCAPE','PORTRAIT'):raise ValueError('Unknown sheet / orientation')
    pw,ph=width_mm/scale,height_mm/scale
    candidates=[]
    for size,(w,h) in SIZES.items():
        if sheet!='AUTO' and sheet!=size:continue
        for orient,W,H in [('LANDSCAPE',w,h),('PORTRAIT',h,w)]:
            if orientation!='AUTO' and orient!=orientation:continue
            for mode in ('FOOTER','SIDE'):
                if mode=='FOOTER':
                    if panel[0]+legend[0]+4>W-2*margin:continue
                    # Footer anchored to bottom; header is measured from page top.
                    rect=(margin,margin+max(panel[1],legend[1])+4,W-margin,H-header)
                else:
                    if max(panel[0],legend[0])>W-2*margin or panel[1]+legend[1]+4>H-2*margin:continue
                    rect=(margin,margin,W-margin-max(panel[0],legend[0])-4,H-header)
                vw,vh=rect[2]-rect[0],rect[3]-rect[1]
                if vw<=0 or vh<=0:continue
                if pw+2*pad<=vw+1e-9 and ph+2*pad<=vh+1e-9:
                    candidates.append(dict(sheet=size,orientation=orient,paper_mm=[W,H],mode=mode,viewport=list(rect),scale=scale,model_printed_mm=[pw,ph],viewport_utilization=pw*ph/(vw*vh),paper_area=W*H,continuation_allowed=allow_continuation))
    if not candidates:return {'status':'HOLD','reason':'No fitting single sheet at approved scale and full panel burden; use larger paper or approved scale change with regenerated annotations. Never split.'}
    # Smallest sheet first, then maximize use of plan viewport. Do not change scale.
    candidates.sort(key=lambda v:(v['paper_area'],-v['viewport_utilization'],v['orientation'],v['mode']))
    return {'status':'FITS_SINGLE_SHEET_ENVELOPES','selected':candidates[0],'alternatives':candidates,'note':'Provisional single-sheet fit only: envelopes must contain all mandatory content and native assembly must pass audit.'}

def recommend_new_project(bounds_by_scale, *, panel, legend, facility_count=None, scale_preference=None, sheet='AUTO', orientation='AUTO', minimum_feature_mm=None, minimum_printed_feature_mm=2.0, allow_continuation=False):
    """Recommend from annotated bounds for each candidate scale (model mm).
    Bounds must come from laid-out facilities and candidate annotations, not just
    the sum of facility footprints. Minimum feature is an optional project-set
    readability limit for geometry; paper text stays >=2.5 mm independently.
    panel and legend are explicit paper-space envelopes. They MUST include ALL
    mandatory information/schedules. No continuation is permitted.
    """
    if allow_continuation:raise ValueError('Continuation sheets prohibited by V4.2 single-sheet policy')
    if not bounds_by_scale:raise ValueError('Need placed facility geometry and annotation envelope at candidate scales')
    if minimum_feature_mm is not None and (not math.isfinite(minimum_feature_mm) or minimum_feature_mm<=0):raise ValueError('Invalid minimum feature')
    if not math.isfinite(minimum_printed_feature_mm) or minimum_printed_feature_mm<=0:raise ValueError('Invalid printed feature limit')
    fits=[];rejected=[]
    for raw,extent in bounds_by_scale.items():
        scale=int(raw)
        if scale not in SCALES or (scale_preference is not None and scale!=scale_preference):continue
        if minimum_feature_mm is not None and minimum_feature_mm/scale<minimum_printed_feature_mm:
            rejected.append({'scale':scale,'reason':'Smallest critical feature below user readability limit'});continue
        r=recommend(*extent,scale,panel=panel,legend=legend,sheet=sheet,orientation=orientation,allow_continuation=allow_continuation)
        if r['status']=='FITS_SINGLE_SHEET_ENVELOPES':fits.extend(r['alternatives'])
        else:rejected.append({'scale':scale,'reason':r['reason']})
    fits.sort(key=lambda a:(a['paper_area'],a['scale'],-a['viewport_utilization']))
    return {'status':'CANDIDATE' if fits else 'HOLD','selected':fits[0] if fits else None,'alternatives':fits,'rejected':rejected,'facility_count':facility_count,'note':'Facility count is descriptive only. Verify annotation reflow, panel packing, actual plot size and geometry after generation; no readable-scale change to an existing DXF without regenerating text, dimensions and linetypes.'}

def model_extent(doc):
    b=bbox.extents(doc.modelspace(),fast=False)
    if not b.has_data:raise ValueError('Empty model')
    return (b.extmin.x,b.extmin.y,b.extmax.x,b.extmax.y)

def export_layout(doc,space,path,scale,has_plan=True):
    import ezdxf,fitz
    from ezdxf.addons.drawing import Frontend,RenderContext,config,layout,pymupdf
    from ezdxf.addons.drawing.pipeline import RenderPipeline2d
    from ezdxf.math import BoundingBox2d
    # Caller supplies disposable reopened DXF. Grid compensation performed once outside.
    W,H=space.dxf_layout.dxf.paper_width,space.dxf_layout.dxf.paper_height
    backend=pymupdf.PyMuPdfBackend();cfg=config.Configuration(background_policy=config.BackgroundPolicy.WHITE,color_policy=config.ColorPolicy.COLOR,lineweight_scaling=1)
    orig=RenderPipeline2d.get_vp_ltype_scale
    try:
        RenderPipeline2d.get_vp_ltype_scale=lambda self:1.0
        Frontend(RenderContext(doc),backend,config=cfg).draw_layout(space,finalize=True)
    finally:RenderPipeline2d.get_vp_ltype_scale=orig
    page=layout.Page(W,H,layout.Units.mm,margins=layout.Margins.all(0));settings=layout.Settings(fit_page=False,scale=1,output_layers=True)
    path.write_bytes(backend.get_pdf_bytes(page,settings=settings,render_box=BoundingBox2d([(0,0),(W,H)])))
    with fitz.open(path) as pdf:
        assert abs(pdf[0].rect.width*25.4/72-W)<.36 and abs(pdf[0].rect.height*25.4/72-H)<.36
        pdf[0].get_pixmap(dpi=100,alpha=False).save(path.with_suffix('.png'))
    if has_plan:
        r=pdf_audit(path);assert r['status']=='PASS',r
        return r
    return None

# These coordinates are the established V4.0 paper panel boxes, not site dimensions.
GROUPS={'control':(940,20,1170,248),'legend':(940,248,1170,404),'notes':(940,404,1170,565),'land':(940,565,1170,651),'screening':(940,651,1170,813),'dyke':(30,20,407,92),'tank':(30,96,407,143),'safety':(415,20,925,142)}

def study_size_screen(w,h,scale,margin=20,pad=4):
    """Necessary area test for unchanged V4 panel envelopes, not a packing proof.
    Does not count unused residual land as paper space or change engineering scale.
    """
    panel_area=sum((c-a)*(d-b) for a,b,c,d in GROUPS.values())
    plan_area=(w/scale+2*pad)*(h/scale+2*pad)
    required=panel_area+plan_area
    rows=[]
    for size,(W,H) in SIZES.items():
        available=(W-2*margin)*(H-2*margin)
        rows.append({'sheet':size,'usable_area_mm2':available,'required_minimum_mm2':required,
                     'status':'AREA_INSUFFICIENT' if available<required else 'REQUIRES_PACKING_CHECK'})
    return {'panel_area_mm2':panel_area,'annotated_plan_envelope_mm2':plan_area,'minimum_combined_area_mm2':required,'sizes':rows}

def validate_single_layout(doc):
    """Refuse extra populated paper layouts, even if the export would omit them."""
    active=[]
    for sp in doc.layouts:
        if sp.name=='Model':continue
        content=[e for e in sp if not(e.dxftype()=='VIEWPORT' and e.dxf.id==1)]
        if content:active.append(sp.name)
    if len(active)!=1:raise ValueError(f'Exactly one populated paper layout required, got {active}')
    return active[0]

def reflow_study(source,out,*,sheet='AUTO',orientation='AUTO',single_sheet=True):
    """V4 full-information adapter. Keep native A0 sheet; no continuation path.
    Smaller paper requires a separately validated complete native packing, not an
    overview-only recommendation. Explicit unsupported request fails closed.
    """
    import ezdxf,fitz
    if not single_sheet:raise ValueError('Single sheet is mandatory; splitting is prohibited')
    if sheet not in ('AUTO',*SIZES) or orientation not in ('AUTO','LANDSCAPE','PORTRAIT'):raise ValueError('Unknown sheet / orientation')
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    doc=ezdxf.readfile(source);name=validate_single_layout(doc)
    if name!='A0_SMT_PROFILE':raise ValueError('Expected complete V4 A0 source, not an overview or partial sheet')
    old=doc.layouts.get(name)
    vp=next(v for v in old.query('VIEWPORT') if v.dxf.id!=1);scale=round(vp.dxf.view_height/vp.dxf.height)
    x,y,X,Y=model_extent(doc);w,h=X-x,Y-y
    screen=study_size_screen(w,h,scale)
    if sheet not in ('AUTO','A0') or orientation not in ('AUTO','LANDSCAPE'):
        raise ValueError('Requested complete format not supported at unchanged scale. Use A0 landscape; no continuation sheets or missing information permitted.')
    # Require each established panel and all source text; no omission allowed.
    panel_text_counts={}
    for key,(a,b,c,d) in GROUPS.items():
        count=0
        for e in old.query('TEXT'):
            bb=bbox.extents([e],fast=False)
            if bb.has_data and bb.extmin.x>=a-.001 and bb.extmax.x<=c+.001 and bb.extmin.y>=b-.001 and bb.extmax.y<=d+.001:count+=1
        if not count:raise ValueError(f'Missing required panel {key}')
        panel_text_counts[key]=count
    if not any(e.dxf.text=='1 of 1' for e in old.query('TEXT')):raise ValueError('Title block must identify sheet 1 of 1')
    before={e.dxf.handle:(e.dxftype(),e.dxfattribs()) for e in doc.modelspace()}
    paper_before={e.dxf.handle:(e.dxftype(),e.dxfattribs()) for e in old}
    for sp in list(doc.layouts):
        if sp.name not in ('Model',name):doc.layouts.delete(sp.name)
    doc.layouts.set_active_layout(name)
    old_util=w*h/(scale**2*vp.dxf.width*vp.dxf.height)
    report={'source':str(source),'scale':scale,'model_bounds_mm':[x,y,X,Y],
        'previous_viewport_utilization':old_util,'viewport_utilization':old_util,
        'size_screen':screen,'sheet':'A0','orientation':'LANDSCAPE','sheet_count':1,
        'single_sheet_required':True,'continuation_allowed':False,'panel_text_counts':panel_text_counts,
        'model_geometry_changed':False,'engineering_status':'HOLD',
        'reason':'Complete native A0 sheet retained at unchanged scale; smaller complete V4 packs are not supported. No continuation.'}
    dest=out/'plot_plan.dxf';doc.saveas(dest);re=ezdxf.readfile(dest);db=re.audit()
    assert not db.errors and not db.fixes
    assert validate_single_layout(re)==name
    after={e.dxf.handle:(e.dxftype(),e.dxfattribs()) for e in re.modelspace()};assert before==after,'Model changed'
    # Saving can normalize viewport flags; verify all non-viewport paper entities exactly.
    after_paper={e.dxf.handle:(e.dxftype(),e.dxfattribs()) for e in re.layouts.get(name) if e.dxftype()!='VIEWPORT'}
    assert {k:v for k,v in paper_before.items() if v[0]!='VIEWPORT'}==after_paper,'Paper content changed'
    report['preserved_paper_entities']=len(after_paper)
    draft=audit(re,scale);report['drafting_audit']=draft;assert not draft['errors'],draft['errors'];assert not draft['potential_text_overlaps'],draft['potential_text_overlaps']
    report['model_entities']=len(before);report['native_dimensions']=len(re.modelspace().query('DIMENSION'));report['dxf_database_errors']=len(db.errors)
    prepare_export(re,scale);f='01_overall_A0.pdf';grid=export_layout(re,re.layouts.get(name),out/f,scale,True)
    with fitz.open(out/f) as pdf:
        assert len(pdf)==1
        report['pdfs']=[{'file':f,'grid':grid,'nominal_paper_mm':[1189,841],'actual_pdf_mm':[pdf[0].rect.width*25.4/72,pdf[0].rect.height*25.4/72]}]
    import shutil
    shutil.copyfile(out/f,out/'sheet_set.pdf')
    (out/'sheet_selection.json').write_text(json.dumps(report,indent=2,default=str));return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--sheet',choices=['AUTO',*SIZES],default='AUTO');p.add_argument('--orientation',choices=['AUTO','LANDSCAPE','PORTRAIT'],default='AUTO');p.add_argument('--single-sheet',action='store_true',default=True,help='Mandatory; retained for backwards compatibility');a=p.parse_args();r=reflow_study(a.source,a.out,sheet=a.sheet,orientation=a.orientation,single_sheet=a.single_sheet);print(json.dumps({k:r[k] for k in ('sheet','orientation','sheet_count','scale','viewport_utilization','previous_viewport_utilization')},indent=2))
