"""Native editable paper-space tables and line/text interference screening (mm)."""
import math
from ezdxf import bbox
from ezdxf.enums import TextEntityAlignment
from shapely.geometry import LineString, box
from drafting_profile import text_attrs

FRAME=(25.,15.,1174.,826.)  # inner A0 frame, not outer border
PADDING_X=3.0
PADDING_Y=1.0
FRAME_GAP=3.0

def text_box(e):
    b=bbox.extents([e],fast=False)
    if not b.has_data: raise ValueError('Text extents unavailable')
    return b.extmin.x,b.extmin.y,b.extmax.x,b.extmax.y

def inside(inner,outer,px=0.,py=0.):
    a,b,c,d=inner;x,y,X,Y=outer
    return a>=x+px-1e-6 and c<=X-px+1e-6 and b>=y+py-1e-6 and d<=Y-py+1e-6

def schedule(space,x,y,width,title,heads,rows,widths,row_height=8.,title_height=12.,frame=FRAME):
    """Draw fixed-width, editable native tables. Reject overflowing data before drawing rules.
    Heights/padding are paper mm, never shrink font. Column widths must sum to width.
    """
    if not all(math.isfinite(v) and v>0 for v in [width,row_height,title_height,*widths]):raise ValueError('Invalid table dimensions')
    if len(heads)!=len(widths) or any(len(r)!=len(widths) for r in rows) or not math.isclose(sum(widths),width,abs_tol=1e-6):raise ValueError('Table column mismatch')
    h=title_height+row_height*(len(rows)+1); top=y+h-title_height
    if not inside((x,y,x+width,y+h),frame,FRAME_GAP,FRAME_GAP):raise ValueError('Table intrudes into sheet-frame clearance')
    created=[]; cells=[]
    def cell(value,rect,role):
        l,b,r,t=rect
        e=space.add_text(str(value),dxfattribs={**text_attrs(role),'layer':'SHEET_NOTE'})
        created.append(e);e.set_placement((l+PADDING_X,(b+t)/2),align=TextEntityAlignment.MIDDLE_LEFT)
        a,B,c,D=text_box(e);e.translate(l+PADDING_X-a,(b+t-B-D)/2,0)
        bb=text_box(e)
        if not inside(bb,rect,PADDING_X,PADDING_Y):raise ValueError(f'Cell overflow: {value!s}; enlarge cell or move table, never shrink lettering')
        cells.append({'text':str(value),'handle':e.dxf.handle,'cell':list(rect),'bounds':list(bb)})
    try:
        cell(title,(x,top,x+width,y+h),'heading')
        for i,row in enumerate([heads]+list(rows)):
            yy=top-(i+1)*row_height;xx=x
            for value,col in zip(row,widths):
                cell(value,(xx,yy,xx+col,yy+row_height),'secondary');xx+=col
    except Exception:
        for e in created:space.delete_entity(e)
        raise
    def line(a,b):space.add_line(a,b,dxfattribs={'layer':'SCHEDULE'})
    space.add_lwpolyline([(x,y),(x+width,y),(x+width,y+h),(x,y+h)],close=True,dxfattribs={'layer':'SCHEDULE'})
    for i in range(len(rows)+1):
        yy=top-i*row_height;line((x,yy),(x+width,yy))
    xx=x
    for col in widths[:-1]:xx+=col;line((xx,y),(xx,top))
    return {'title':title,'table_bounds':[x,y,x+width,y+h],'cells':cells}

def paper_line_collisions(doc,clearance_mm=0.5):
    """Screen paper-space standalone text against plotted straight LINE / LWPOLYLINE segments.
    Ignores nonplot layers and viewport geometry; curved polylines and block internals are out of scope.
    Uses text extents plus clearance and half the plotted stroke weight.
    """
    issues=[]; checked=0; segments=0; unavailable=[]
    for space in doc.layouts:
        if space.name=='Model':continue
        lines=[]; texts=[]
        for e in space:
            if e.dxftype() not in ("TEXT","MTEXT","LINE","LWPOLYLINE"):continue
            if e.dxf.layer not in doc.layers:continue
            layer=doc.layers.get(e.dxf.layer)
            if not layer.dxf.plot or layer.is_off() or layer.is_frozen() or e.dxf.invisible:continue
            t=e.dxftype();handle=e.dxf.handle
            if t in ('TEXT','MTEXT'):
                try:texts.append((handle,e.dxf.text if t=='TEXT' else e.text,box(*text_box(e))))
                except Exception:unavailable.append(handle)
            elif t in ('LINE','LWPOLYLINE'):
                if t=='LINE':pts=[tuple(e.dxf.start)[:2],tuple(e.dxf.end)[:2]]
                else:
                    if e.has_arc:continue
                    pts=[tuple(p) for p in e.get_points('xy')]
                    if e.closed:pts.append(pts[0])
                if len(pts)<2:continue
                lw=e.dxf.lineweight
                if lw<0:lw=layer.dxf.lineweight
                if lw<0:lw=25
                lines.append((handle,e.dxf.layer,LineString(pts),lw/200.));segments+=len(pts)-1
        for th,txt,bb in texts:
            checked+=1
            for lh,layer,g,half in lines:
                dist=bb.distance(g)
                if dist+1e-8<clearance_mm+half:issues.append({'space':space.name,'text_handle':th,'text':txt,'line_handle':lh,'line_layer':layer,'clearance_mm':round(dist-half,3)})
    return {'text_entities_checked':checked,'line_segments_checked':segments,'minimum_clearance_mm':clearance_mm,'collisions':issues,'unavailable_bounds':unavailable}
