"""Native DXF typography and lineweight profile; all dimensions in printed mm.
No geometry or colour changes. Explicit semantic roles for new CAD generators.
"""
import argparse, json, math
from pathlib import Path
import ezdxf
from ezdxf import bbox
from ezdxf.enums import TextEntityAlignment
ROOT=Path(__file__).resolve().parents[1]
PROFILE=json.loads((ROOT/'references/DXF_DRAFTING_PROFILE.json').read_text())

def install(doc):
    for name, font in PROFILE['fonts'].items():
        if name not in doc.styles: doc.styles.new(name,dxfattribs={'font':font,'height':0,'width':1,'oblique':0})
    doc.header['$LWDISPLAY']=True
    doc.header['$TEXTSTYLE']='PP_REGULAR'
    # Do not change semantic colour or linetype here.
    for name, weight in PROFILE['weights'].items():
        if name in doc.layers: doc.layers.get(name).dxf.lineweight=weight
    return doc

def text_attrs(role, scale=1):
    if not math.isfinite(scale) or scale<=0: raise ValueError('positive plot scale denominator required')
    spec=PROFILE['text_roles'][role]
    return {'height':spec['paper_mm']*scale,'style':spec['style'],'color':256,'lineweight':-1,'linetype':'BYLAYER'}

def add_text(space,text,point,role='note',scale=1,layer='TEXT',rotation=0,center=False):
    e=space.add_text(str(text),dxfattribs={**text_attrs(role,scale),'layer':layer,'rotation':rotation})
    e.set_placement(point,align=TextEntityAlignment.MIDDLE_CENTER if center else TextEntityAlignment.LEFT)
    return e

def legacy_role(h,layer='TEXT',model=False):
    # Compatibility adapter only; new generators must supply semantic role.
    if layer in ('GRID_LABEL','SHEET_ZONE'):return 'secondary'
    if model:return 'tag' if h>=2.2 else 'secondary'
    if h>=5.5:return 'title'
    if h>=3.8:return 'heading'
    return 'note' if h>=2.8 else 'secondary'

def dimension_overrides(doc,scale):
    """Nonannotative dimension sizes in model mm. Do not alter measurement factor or values."""
    if not math.isfinite(scale) or scale<=0:raise ValueError('positive scale required')
    return {'dimtxsty':'PP_REGULAR','dimtxt':2.5*scale,'dimasz':2.0*scale,'dimexo':0.7*scale,'dimexe':1.2*scale,'dimgap':0.8*scale,'dimscale':1,'dimlwd':18,'dimlwe':13}

def audit(doc,model_scale=None):
    errors=[]; holds=[]; labels=0; dimensions=0; collisions=[]
    for l in doc.layers:
        name=l.dxf.name
        if name in PROFILE['weights'] and l.dxf.lineweight!=PROFILE['weights'][name]:errors.append(f'{name}: incorrect native lineweight')
    if not doc.header.get('$LWDISPLAY'):errors.append('LWDISPLAY not enabled')
    for space in doc.layouts:
        model=space.name=='Model'; scale=model_scale if model else 1
        if model and not scale:
            scales={round(1/v.get_scale(),6) for lay in doc.layouts if lay.name!='Model' for v in lay.query('VIEWPORT') if v.dxf.id!=1 and v.get_scale()>0}
            if len(scales)==1:scale=scales.pop()
            else:holds.append('Model scale ambiguous: supply explicit denominator or per-viewport text review')
        bounds=[]
        for e in space:
            t=e.dxftype(); h=e.dxf.handle; layer=e.dxf.layer
            if layer in PROFILE['weights'] and t not in ('VIEWPORT',) and e.dxf.lineweight!=-1:errors.append(f'{h}: lineweight override, expected BYLAYER')
            if t in ('TEXT','MTEXT'):
                labels+=1
                if e.dxf.style not in PROFILE['fonts']:errors.append(f'{h}: uncontrolled text style {e.dxf.style}')
                height=e.dxf.height if t=='TEXT' else e.dxf.char_height
                if scale and height/scale < 2.5-1e-6:errors.append(f'{h}: printed text below 2.5 mm')
                try:
                    b=bbox.extents([e],fast=False)
                    if b.has_data:bounds.append((h,b.extmin.x,b.extmin.y,b.extmax.x,b.extmax.y))
                    else:holds.append(f'{h}: text bounds unavailable')
                except Exception:holds.append(f'{h}: text bounds unavailable')
            if t=='DIMENSION':
                dimensions+=1; ov=e.override(); ds=ov.dimstyle_attribs; base=doc.dimstyles.get(e.dxf.dimstyle)
                get=lambda k: ds.get(k,base.dxf.get(k))
                effective=float(get('dimtxt') or 0)*float(get('dimscale') or 1)
                if scale and effective/scale<2.5-1e-6:errors.append(f'{h}: plotted dimension text below 2.5 mm')
                st=get('dimtxsty'); style=doc.entitydb.get(st) if st else None
                if st!='PP_REGULAR' and (style is None or style.dxf.name!='PP_REGULAR'):errors.append(f'{h}: dimension font not controlled')
                if get('dimlwd')!=18 or get('dimlwe')!=13:errors.append(f'{h}: dimension/extension lineweight not controlled')
        # Conservative rectangular text overlap screening, separately in each space.
        for i,(h,x,y,X,Y) in enumerate(bounds):
            for k,a,b,A,B in bounds[i+1:]:
                if min(X,A)-max(x,a)>1e-6 and min(Y,B)-max(y,b)>1e-6:collisions.append({'space':space.name,'handles':[h,k]})
    from grid_profile import audit as grid_audit
    if model_scale:
        grid=grid_audit(doc,model_scale)
        errors.extend(grid["errors"])
    from schedule_layout import paper_line_collisions
    paper=paper_line_collisions(doc)
    if paper['collisions']:errors.append(f"{len(paper['collisions'])} paper-space text/line clearance violations")
    if paper['unavailable_bounds']:errors.append('Paper-space text extents unavailable')
    if collisions:holds.append('Potential label overlaps: resolve by moving labels, leaders or larger detail views; do not shrink text below minimum')
    holds.append('Independent full-sheet visual review required: dimension blocks, line/text intersections, title block fit, plot driver and font substitution')
    return {'status':'FAIL' if errors else 'HOLD','errors':errors,'holds':holds,'text_entities':labels,'native_dimensions':dimensions,'potential_text_overlaps':collisions,'paper_text_line_audit':paper}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('dxf',type=Path);p.add_argument('--scale',type=float);p.add_argument('--report',type=Path);a=p.parse_args();r=audit(ezdxf.readfile(a.dxf),a.scale);s=json.dumps(r,indent=2);print(s)
    if a.report:a.report.write_text(s+'\n')
    return 1 if r['errors'] else 0
if __name__=='__main__':raise SystemExit(main())
