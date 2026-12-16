"""Replace right-hand title and information column without changing model geometry."""
import argparse,json
from pathlib import Path
import ezdxf,fitz
from ezdxf.addons.drawing import Frontend,RenderContext,config,layout,pymupdf
from ezdxf.addons.drawing.pipeline import RenderPipeline2d
from ezdxf.math import BoundingBox2d
from grid_profile import audit,pdf_audit,prepare_export
from road_annotation import road_radius_dimensions
from controlled_title_block import replace_demo_column
from drafting_profile import audit as drafting_audit

def snapshot(doc,excluded=()):
    return {e.dxf.handle:(e.dxftype(),str(e.dxfattribs()),e.get_measurement() if e.dxftype()=='DIMENSION' else None) for e in doc.modelspace() if e.dxf.handle not in excluded}

def run(src,dst):
    dst.mkdir(parents=True,exist_ok=True);result=[];combined=fitz.open()
    for opt in 'ABC':
        out=dst/opt;out.mkdir(exist_ok=True);d=ezdxf.readfile(src/opt/'plot_plan_A0.dxf');p=d.layouts.get('A0_SMT_PROFILE');vp=next(v for v in p.query('VIEWPORT') if v.dxf.id!=1);scale=round(1/vp.get_scale());before=snapshot(d)
        viewport_before=str(vp.dxfattribs())
        report=replace_demo_column(d,opt,scale)
        fn=out/'plot_plan_A0.dxf';d.saveas(fn);re=ezdxf.readfile(fn);assert before==snapshot(re);assert str(next(v for v in re.layouts.get(p.name).query('VIEWPORT') if v.dxf.id!=1).dxfattribs())==viewport_before;assert not road_radius_dimensions(re);assert not re.audit().errors;assert audit(re,scale)['status']=='PASS'
        da=drafting_audit(re,scale);assert not da['errors'],da['errors'];assert not da['potential_text_overlaps'],da['potential_text_overlaps']
        (out/'title_block_qa.json').write_text(json.dumps({'title_block':report,'drafting':da},indent=2))
        prepare_export(re,scale);backend=pymupdf.PyMuPdfBackend();cfg=config.Configuration(background_policy=config.BackgroundPolicy.WHITE,color_policy=config.ColorPolicy.COLOR,lineweight_scaling=1)
        orig=RenderPipeline2d.get_vp_ltype_scale
        try:RenderPipeline2d.get_vp_ltype_scale=lambda self:1.0;Frontend(RenderContext(re),backend,config=cfg).draw_layout(re.layouts.get(p.name),finalize=True)
        finally:RenderPipeline2d.get_vp_ltype_scale=orig
        page=layout.Page(1189,841,layout.Units.mm,margins=layout.Margins.all(0));settings=layout.Settings(fit_page=False,scale=1,output_layers=True);pdf=out/'plot_plan_A0.pdf';pdf.write_bytes(backend.get_pdf_bytes(page,settings=settings,render_box=BoundingBox2d([(0,0),(1189,841)])))
        pr=pdf_audit(pdf);assert pr['status']=='PASS',pr
        with fitz.open(pdf) as f:
            combined.insert_pdf(f);f[0].get_pixmap(dpi=85,alpha=False).save(out/'plot_plan.png')
        dims=list(re.modelspace().query('DIMENSION'));row={'option':opt,'title_cells':len(report['cells']),'native_dimensions':len(dims),'model_entities_unchanged':True,'viewport_unchanged':True,'dxf_audit_errors':0,'paper_text_line_collisions':len(da['paper_text_line_audit']['collisions']),'text_overlaps':len(da['potential_text_overlaps']),'pdf_grid':pr};result.append(row);print(opt,row,flush=True)
    combined.save(dst/'three_A0_plot_plans.pdf');combined.close();(dst/'title_block_validation.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.source,a.out)
