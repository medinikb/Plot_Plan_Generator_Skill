"""Select a template for new annotated layouts (no implicit geometry generation)."""
import argparse,json
from pathlib import Path
from adaptive_sheet import recommend_new_project
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();r=recommend_new_project(**json.loads(a.input.read_text()));s=json.dumps(r,indent=2);print(s)
    if a.report:a.report.write_text(s+'\n')
    raise SystemExit(0 if r['status']=='CANDIDATE' else 2)
