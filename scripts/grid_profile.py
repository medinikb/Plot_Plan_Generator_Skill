"""Scale-stable native model-space linetypes for one-scale plot plans.
Physical pattern lengths are expressed in paper mm, model entities carry the
viewport denominator, and PSLTSCALE=0 prevents a second viewport rescaling.
Paper-space entities retain their own (normally unity) scale.
"""
import math
from pathlib import Path
import json
DOT_MARK_MM=.25
DOT_GAP_MM=2.0

def apply(doc,scale):
    scale=float(scale)
    if not math.isfinite(scale) or scale<=0: raise ValueError('positive viewport denominator required')
    if 'GRID' not in doc.layers: return doc
    if 'PP_DOT' in doc.linetypes: doc.linetypes.remove('PP_DOT')
    doc.linetypes.new('PP_DOT',dxfattribs={'description':'Grey dotted grid - short mark and clear gap','pattern':[DOT_MARK_MM+DOT_GAP_MM,DOT_MARK_MM,-DOT_GAP_MM]})
    layer=doc.layers.get('GRID');layer.dxf.linetype='PP_DOT';layer.rgb=(160,160,160);layer.dxf.lineweight=13
    doc.header['$LTSCALE']=1;doc.header['$PSLTSCALE']=0;doc.header['$CELTSCALE']=1
    # Normalize patterned model entities created by this skill. All current
    # terminal patterns are authored in paper mm. Continuous entities untouched.
    for e in doc.modelspace():
        if not e.dxf.is_supported('linetype') or e.dxf.layer not in doc.layers:continue
        name=e.dxf.linetype
        if name.upper()=='BYLAYER':name=doc.layers.get(e.dxf.layer).dxf.linetype
        if name.upper().startswith('PP_'):
            e.dxf.ltscale=scale
        if e.dxf.layer=='GRID' and e.dxftype()=='LINE':
            e.dxf.linetype='BYLAYER';e.dxf.ltscale=scale;e.dxf.color=256;e.dxf.lineweight=-1
    for sp in doc.layouts:
        if sp.name=='Model':continue
        for e in sp.query('LINE[layer=="GRID"]'):
            e.dxf.linetype='BYLAYER';e.dxf.ltscale=1;e.dxf.color=256;e.dxf.lineweight=-1
    return doc

def audit(doc,scale):
    errors=[]; grid=list(doc.modelspace().query('LINE[layer=="GRID"]'))
    if not grid:return {'grid_lines':0,'errors':[],'status':'NOT_APPLICABLE'}
    l=doc.layers.get('GRID');t=doc.linetypes.get('PP_DOT');p=list(t.pattern_tags.compile())
    if l.dxf.linetype!='PP_DOT' or tuple(l.rgb)!=(160,160,160) or l.dxf.lineweight!=13:errors.append('incorrect grid layer profile')
    if len(p)!=2 or abs(p[0]-DOT_MARK_MM)>1e-6 or abs(p[1]-DOT_GAP_MM)>1e-6:errors.append('incorrect dotted mark/gap pattern')
    if doc.header.get('$PSLTSCALE')!=0 or doc.header.get('$LTSCALE')!=1:errors.append('incorrect global linetype scaling')
    if any(abs(e.dxf.ltscale-float(scale))>1e-6 or e.dxf.linetype!='BYLAYER' for e in grid):errors.append('model grid linetype scale does not match plot scale')
    return {'grid_lines':len(grid),'model_linetype_scale':float(scale),'paper_mark_mm':DOT_MARK_MM,'paper_gap_mm':DOT_GAP_MM,'errors':errors,'status':'FAIL' if errors else 'PASS'}

def pdf_audit(path):
    """Inspect actual vector grid marks, including real spaces between strokes."""
    import fitz,statistics
    with fitz.open(path) as pdf:
        marks=[];gaps=[];paths=0; long=[]
        for page in pdf:
            for d in page.get_drawings():
                if d.get('layer','').lower()!='grid':continue
                segs=[(a,b) for typ,*rest in d['items'] if typ=='l' for a,b in [rest]]
                if not segs:continue
                paths+=1
                for a,b in segs:
                    length=abs(b-a)*25.4/72;marks.append(length)
                    if length>DOT_MARK_MM+.08:long.append(length)
                for (_,b),(c,_) in zip(segs,segs[1:]):
                    gap=abs(c-b)*25.4/72
                    if gap<4:gaps.append(gap)
        good=bool(marks and gaps and paths>1 and not long and abs(statistics.median(marks)-DOT_MARK_MM)<.05 and abs(statistics.median(gaps)-DOT_GAP_MM)<.08)
        return {'paths':paths,'marks':len(marks),'median_mark_mm':statistics.median(marks) if marks else None,'median_gap_mm':statistics.median(gaps) if gaps else None,'overlong_marks':len(long),'status':'PASS' if good else 'FAIL'}

def prepare_export(doc,scale):
    """In-memory export copy only: ezdxf's viewport renderer applies its own
    viewport compensation independently of PSLTSCALE. Do not save this copy."""
    for e in doc.modelspace():
        if not e.dxf.is_supported('linetype') or e.dxf.layer not in doc.layers:continue
        name=e.dxf.linetype
        if name.upper()=='BYLAYER':name=doc.layers.get(e.dxf.layer).dxf.linetype
        if name.upper().startswith('PP_'):e.dxf.ltscale=e.dxf.ltscale/float(scale)
    return doc
