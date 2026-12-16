#!/usr/bin/env python3
"""Limited structural DXF audit. Not geometric, visual or engineering certification."""
import argparse
import json
from pathlib import Path
import sys
import ezdxf

DEFAULT = Path(__file__).resolve().parents[1] / 'references' / 'CAD_STANDARD.json'


def audit(path, cfg):
    doc = ezdxf.readfile(path)
    auditor = doc.audit()
    results = []
    def record(rule, ok, evidence):
        results.append({'rule_id':rule, 'result':'PASS' if ok else 'FAIL', 'evidence':evidence})
    record('CAD-01-DB', not auditor.errors and not auditor.fixes,
           {'remaining_errors':len(auditor.errors),'automatic_fixes':len(auditor.fixes)})
    record('CAD-02-UNITS', doc.header.get('$INSUNITS') == cfg['insunits'], doc.header.get('$INSUNITS'))
    # Only top-level model-space entities. Block contents, layout and xrefs need separate review.
    ents = list(doc.modelspace())
    record('CAD-MODEL-NONEMPTY', bool(ents), len(ents))
    approved = cfg['layers']
    used = {e.dxf.layer.upper() for e in ents}
    unknown = sorted(used - set(approved))
    record('CAD-03-LAYERS', not unknown, {'unapproved_used_layers':unknown})
    mismatches = []
    for name in sorted(used & set(approved)):
        if name not in doc.layers:
            mismatches.append([name,'missing layer']); continue
        layer = doc.layers.get(name)
        spec = approved[name]
        if layer.dxf.linetype.upper() != spec['linetype'] or layer.dxf.linetype not in doc.linetypes:
            mismatches.append([name,'linetype',layer.dxf.linetype,spec['linetype']])
        if layer.dxf.lineweight != spec['lineweight_100th_mm']:
            mismatches.append([name,'lineweight',layer.dxf.lineweight,spec['lineweight_100th_mm']])
        if 'rgb' in spec and tuple(layer.rgb or ()) != tuple(spec['rgb']):
            mismatches.append([name,'rgb',layer.rgb,spec['rgb']])
    record('CAD-03-LAYER-PROPERTIES', not mismatches,mismatches)
    overrides = []
    for e in ents:
        if e.dxf.color != 256 or e.dxf.linetype.upper() != 'BYLAYER' or e.dxf.lineweight != -1 or e.dxf.hasattr('true_color'):
            overrides.append(e.dxf.handle)
    record('CAD-03-BYLAYER',not overrides,overrides)
    record('CAD-04-GRID-PRESENT','GRID' in used, sorted(used))
    dimensions = [e for e in ents if e.dxftype() == 'DIMENSION']
    record('CAD-06-NATIVE-MODEL-DIMENSIONS',bool(dimensions),len(dimensions))
    # Empty or <> is automatic; a prefix/suffix around <> retains calculated value.
    overrides = [e.dxf.handle for e in dimensions if e.dxf.text and '<>' not in e.dxf.text]
    record('DIM-02-NO-STATIC-OVERRIDES',bool(dimensions) and not overrides,overrides)
    return {'file':str(path),'scope':'top-level model-space entities only; proposed baseline configuration',
            'results':results,'not_checked':['block contents and paper-space entities','associativity and dimension geometry correctness','line pattern rendering and scale','visual collisions and layout quality','approved design inputs, gate geometry and OISD compliance','AutoCAD compatibility and plotted PDF'],'overall_structural_status':'FAIL' if any(r['result']=='FAIL' for r in results) else 'PASS'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dxf',type=Path)
    parser.add_argument('--config',type=Path,default=DEFAULT)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    try:
        result=audit(args.dxf,json.loads(args.config.read_text()))
    except Exception as exc:
        result={'overall_structural_status':'ERROR','error':str(exc)}
    out=json.dumps(result,indent=2)
    if args.output: args.output.write_text(out+'\n')
    print(out)
    return 0 if result['overall_structural_status']=='PASS' else 1

if __name__=='__main__': sys.exit(main())
