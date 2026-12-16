"""Local, deterministic topology and dimension search; engineering HOLDs remain."""
import argparse,contextlib,copy,io,json,tempfile
from pathlib import Path
from demo_v40 import build
from terminal_siting import review_study

def objective(r):return (r['land_m2'],round(r['side_clearance_excess_m'],3),round(r['road_area_m2'],3))
def optimize(option,seed,out,steps=(10,5,1)):
    history=[];seen=set();out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        def evaluate(p):
            key=json.dumps(p,sort_keys=True)
            if key in seen:return None
            seen.add(key)
            try:
                with contextlib.redirect_stdout(io.StringIO()):r=build(option,Path(td),False,p)
                score=objective(r);history.append({'params':p,'screen':'NUMERICAL_HOLD_CANDIDATE','objective':score});return score,r
            except (ValueError,AssertionError,KeyError) as e:
                history.append({'params':p,'screen':'REJECTED','reason':str(e) or 'Geometry / mapped engineering screen failed'});return None
        best=copy.deepcopy(seed);initial=evaluate(best)
        if initial is None:raise ValueError('Seed did not meet numerical screens')
        score,report=initial
        def attempt(q):
            nonlocal best,score,report
            if any(v<=0 for row in q['rows'] for v in row) or any(v<=0 for v in q['heights']):return False
            res=evaluate(q)
            if res and res[0]<score:score,report=res;best=q;return True
            return False
        for connectors in ([],[0],[3],[0,3]):
            q=copy.deepcopy(best);q['rear_connectors']=connectors;attempt(q)
        for step in steps:
            for j in range(len(best['heights'])):
                while True:
                    q=copy.deepcopy(best);q['heights'][j]-=step
                    if not attempt(q):break
            for i in range(len(best['rows'])):
                for j in range(len(best['rows'][i])):
                    q=copy.deepcopy(best);q['rows'][i][j]-=step;attempt(q)
            if 'width' not in best and len({len(row) for row in best['rows']})==1:
                for j in range(len(best['rows'][0])):
                    q=copy.deepcopy(best)
                    for row in q['rows']:row[j]-=step
                    attempt(q)
    (out/'search_log.json').write_text(json.dumps(history,indent=2));(out/'selected_parameters.json').write_text(json.dumps(best,indent=2));print(option,'evaluated',len(history),'selected',score,flush=True)
    return best,report

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seeds',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--option',choices=['A','B','C','all'],default='all');ap.add_argument('--render',action='store_true');a=ap.parse_args();seeds=json.loads(a.seeds.read_text());out=a.out;out.mkdir(parents=True,exist_ok=True);ps={}
    for option in ('ABC' if a.option=='all' else a.option):
        ps[option],_=optimize(option,seeds[option],out/option)
        build(option,out/option,a.render,ps[option]);(out/'selected_parameters.json').write_text(json.dumps(ps,indent=2))
    if a.option=='all':
        study=review_study([json.loads((out/o/'engineering_model.json').read_text()) for o in 'ABC']);(out/'study_review.json').write_text(json.dumps(study,indent=2));assert study['status']!='FAIL',study
if __name__=='__main__':main()
