import argparse,json
from pathlib import Path
import ezdxf,fitz
from ezdxf.addons.drawing import Frontend,RenderContext,config,layout,pymupdf
from ezdxf.addons.drawing.pipeline import RenderPipeline2d
from ezdxf.math import BoundingBox2d
from grid_profile import apply,audit,pdf_audit
from collections import Counter

def run(src,dst):
    dst.mkdir(parents=True,exist_ok=True); results=[]; combined=fitz.open()
    for opt in 'ABC':
        out=dst/opt;out.mkdir(exist_ok=True);d=ezdxf.readfile(src/opt/'plot_plan_A0.dxf'); p=d.layouts.get('A0_SMT_PROFILE');vp=next(v for v in p.query('VIEWPORT') if v.dxf.id!=1);scale=round(1/vp.get_scale()); before=Counter(e.dxftype() for e in d.modelspace()); dims=[e.get_measurement() for e in d.modelspace().query('DIMENSION')];apply(d,scale)
        fn=out/'plot_plan_A0.dxf';d.saveas(fn);re=ezdxf.readfile(fn); r=audit(re,scale);assert not r['errors'];assert not re.audit().errors;assert before==Counter(e.dxftype() for e in re.modelspace());assert dims==[e.get_measurement() for e in re.modelspace().query('DIMENSION')]
        from grid_profile import prepare_export
        prepare_export(re,scale)
        backend=pymupdf.PyMuPdfBackend(); cfg=config.Configuration(background_policy=config.BackgroundPolicy.WHITE,color_policy=config.ColorPolicy.COLOR,lineweight_scaling=1)
        orig=RenderPipeline2d.get_vp_ltype_scale
        try:RenderPipeline2d.get_vp_ltype_scale=lambda self:1.0;Frontend(RenderContext(re),backend,config=cfg).draw_layout(re.layouts.get(p.name),finalize=True)
        finally:RenderPipeline2d.get_vp_ltype_scale=orig
        page=layout.Page(1189,841,layout.Units.mm,margins=layout.Margins.all(0)); settings=layout.Settings(fit_page=False,scale=1,output_layers=True);pdf=out/'plot_plan_A0.pdf';pdf.write_bytes(backend.get_pdf_bytes(page,settings=settings,render_box=BoundingBox2d([(0,0),(1189,841)])))
        pr=pdf_audit(pdf);print(opt,r,pr,flush=True);assert pr['status']=='PASS',pr
        with fitz.open(pdf) as f:
            combined.insert_pdf(f);f[0].get_pixmap(dpi=85,alpha=False).save(out/'plot_plan.png')
            paths=[x for x in f[0].get_drawings() if x.get('layer')=='grid' and x['rect'].width>500];g=paths[-2];y=g['rect'].y0;x=g['rect'].x0+90;clip=fitz.Rect(x,y-35,x+200,y+35);f[0].get_pixmap(matrix=fitz.Matrix(3,3),clip=clip,alpha=False).save(out/'grid_detail.png')
        results.append({'option':opt,'scale':scale,**r,**{'pdf_'+k:v for k,v in pr.items()},'native_dimensions':len(dims),'geometry_counts_preserved':True,'dimension_measurements_preserved':True})
    combined.save(dst/'three_A0_plot_plans.pdf');combined.close();(dst/'grid_validation.json').write_text(json.dumps(results,indent=2));return results
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.source,a.out)
