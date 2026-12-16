"""Verify the colour postprocessor against a generated demo's original CAD geometry."""
import collections, colorsys, json, math, sys
from pathlib import Path
import ezdxf, fitz
from apply_colour import P, rgb

def check_folder(p):
    before=ezdxf.readfile(p/'marketing_terminal_A0.dxf'); after=ezdxf.readfile(p/'marketing_terminal_A0_colour.dxf')
    orig=list(before.modelspace()); m=after.modelspace(); checks={}
    def check(k,ok):
        checks[k]='PASS' if ok else 'FAIL'
        if not ok: raise AssertionError(f'{p.name}: {k}')
    check('database_integrity',not after.audit().errors)
    def attrs(e):return {k:v for k,v in e.dxfattribs().items() if k not in ('layer','owner','color','true_color','lineweight','linetype')}
    def same(e):
        f=after.entitydb.get(e.dxf.handle)
        if f is None or f.dxftype()!=e.dxftype() or attrs(f)!=attrs(e): return False
        if e.dxftype()=='LWPOLYLINE':return list(map(tuple,e.get_points()))==list(map(tuple,f.get_points()))
        return True
    check('all_original_model_entities_retained',all(same(e) for e in orig) and len(orig)==len(m))
    dims=list(m.query('DIMENSION')); check('native_dimension_values_retained',all(math.isclose(e.get_measurement(),before.entitydb.get(e.dxf.handle).get_measurement(),abs_tol=.001) for e in dims) and len(dims)==len(before.modelspace().query('DIMENSION')))
    check('road_arc_geometry_retained',len(m.query('ARC[layer=="ROAD_EDGE"]'))==30 and len(m.query('ARC[layer=="ROAD_CENTER"]'))==3)
    check('tank_category_counts',all(len(m.query(f'CIRCLE[layer=="TANK_{k}"]'))==n for k,n in [('MS',3),('HSD',4),('ETHANOL',1),('BIODIESEL',1)]))
    check('colour_palette_matches',all(tuple(after.layers.get(k).rgb)==rgb(v[0]) for k,v in P.items()))
    check('boundary_road_dyke_lineweights',all(after.layers.get(k).dxf.lineweight==n for k,n in [('BOUNDARY_WALL',70),('PLOT_BOUNDARY',70),('ROAD_EDGE',50),('DYKE_WALL',50)]))
    check('no_model_area_fills_or_fill_layers',not m.query('HATCH MPOLYGON SOLID TRACE') and not any(l.dxf.name.endswith('_FILL') for l in after.layers))
    check('grey_dotted_grid',after.layers.get('GRID').dxf.linetype=='PP_DOT' and tuple(after.layers.get('GRID').rgb)==(160,160,160))
    check('viewport_scale',all(abs(v.get_scale()-1/500)<1e-10 for v in after.layouts.get('A0-OVERALL-PLOT-PLAN').query('VIEWPORT') if v.dxf.id!=1))
    def yellow(c):
        h,s,v=colorsys.rgb_to_hsv(*c);return 45<=h*360<=75 and s>=.12
    with fitz.open(p/'marketing_terminal_A0_colour.pdf') as f:
        pg=f[0];dr=pg.get_drawings();check('a0_pdf_size',abs(pg.rect.width*25.4/72-1189)<1 and abs(pg.rect.height*25.4/72-841)<1)
        check('no_coloured_pdf_fills',all(x.get('fill') in (None,(0.0,0.0,0.0),(1.0,1.0,1.0)) for x in dr))
        cols=[x[k] for x in dr for k in ('color','fill') if x.get(k) is not None]
        textcols=[s['color'] for b in pg.get_text('dict')['blocks'] if 'lines' in b for l in b['lines'] for s in l['spans']]
        cols += [tuple(((c>>i)&255)/255 for i in (16,8,0)) for c in textcols]
        check('no_yellow_in_pdf_vector_or_text_colours',not any(yellow(c) for c in cols))
        check('colour_legend_present',any('COLOUR LEGEND' in e.dxf.text for e in after.layouts.get('A0-OVERALL-PLOT-PLAN').query('TEXT')))
    return {'option':p.name,'checks':checks,'native_dimensions':len(dims),'engineering_status':'HOLD','scope':'Reopened CAD and vector PDF tests; not an AutoCAD or physical print test.'}
if __name__=='__main__':
    root=Path(sys.argv[1]);r=[check_folder(root/a) for a in 'ABC'];(root/'colour_qa.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
