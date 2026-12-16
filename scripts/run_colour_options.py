"""Reproduce the study-specific three-option colour demonstration."""
import argparse, subprocess, sys, json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();root=a.out.resolve();root.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent
def run(name,*args):subprocess.run([sys.executable,str(here/name),*map(str,args)],check=True)
for option in 'ABC':
    out=root/option
    run('generate_option_demo.py','--option',option,'--out',out)
    run('verify_option_demo.py',out)
    run('audit_dxf.py',out/'marketing_terminal_A0.dxf','--output',out/'strict_audit.json')
run('apply_colour.py',root,root)
run('verify_colour_demo.py',root)

# V3 never classifies held/rejected demonstration drawings as feasible alternatives.
reports={o:json.loads((root/o/'oisd_review.json').read_text()) for o in 'ABC'}
summary={o:{k:r[k] for k in ('status','pair_count','pair_counts','gate_counts','eligible_for_optimization')} for o,r in reports.items()}
(root/'engineering_release_status.json').write_text(json.dumps({'status':'REVIEW_ONLY_NOT_FEASIBLE_RELEASE','options':summary},indent=2))
