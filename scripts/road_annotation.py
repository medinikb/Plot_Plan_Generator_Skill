"""Overall plan policy: suppress road radius annotations, not road geometry."""
import re

def road_radius_dimensions(doc):
    m=doc.modelspace()
    arcs=[a for a in m.query('ARC') if a.dxf.layer in ('ROAD_EDGE','ROAD_CENTER')]
    return [e for e in m.query('DIMENSION') if e.dimtype==4 and any(a.dxf.center.distance(e.dxf.defpoint)<.01 and abs(a.dxf.radius-e.get_measurement())<.01 for a in arcs)]

def suppress(doc):
    m=doc.modelspace(); removed=[]
    for e in road_radius_dimensions(doc):
        removed.append({'handle':e.dxf.handle,'radius_mm':float(e.get_measurement()),'center_mm':list(e.dxf.defpoint)})
        m.delete_entity(e)
    # Explicit known overall-plan summary phrase; keep road width.
    for p in doc.layouts:
        if p.name=='Model':continue
        for e in p.query('TEXT'):
            if re.search(r'\bkerb R\d',e.dxf.text,re.I):
                e.dxf.text=re.sub(r'; kerb R[\d.]+ m; bend(?: centre)? R[\d.]+ m(?: \(assumed\))?', '', e.dxf.text,flags=re.I)
    return removed
