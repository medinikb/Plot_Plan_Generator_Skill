"""V4.5 road-link economy screen. Metres. Native junction regeneration is mandatory.
Conservative fixed-facility pruning; not a routing/swept-path or regulatory approval engine.
"""
from collections import defaultdict
from shapely.geometry import Polygon, LineString, shape, mapping
from adaptive_topology import road_graph, build_adaptive_network, side_clearance_report
from plot_compaction import battery_limits
import itertools, math, copy

def graph_data(segments):
    nodes, links=road_graph(segments)
    adj=defaultdict(set)
    for a,b in links:adj[a].add(b);adj[b].add(a)
    if not links:raise ValueError('Empty network')
    seen=set();todo=[links[0][0]]
    while todo:
        a=todo.pop()
        if a in seen:continue
        seen.add(a);todo.extend(adj[a]-seen)
    if len(seen)!=len(nodes):raise ValueError('Disconnected road graph')
    endpoints={nodes[k] for k,v in adj.items() if len(v)==1}
    # Count physical bridge length; merging straight links must not alter this metric.
    clock=0;disc={};low={};bridges=[]
    def visit(u,p=None):
        nonlocal clock
        clock+=1;disc[u]=low[u]=clock
        for v in adj[u]:
            if v==p:continue
            if v in disc:low[u]=min(low[u],disc[v]);continue
            visit(v,u);low[u]=min(low[u],low[v])
            if low[v]>disc[u]:bridges.append((nodes[u],nodes[v]))
    visit(links[0][0]);return nodes,links,adj,endpoints,sum(math.dist(a,b) for a,b in bridges)

def removable_paths(segments):
    nodes,links,adj,_,_=graph_data(segments)
    edges=[(nodes[a],nodes[b]) for a,b in links]
    idx={frozenset((a,b)):i for i,(a,b) in enumerate(links)};paths=set()
    # A removable path includes intervening degree-2 corners. Do not leave stubs.
    for a in adj:
        if len(adj[a])<3:continue
        for b in adj[a]:
            prev,cur=a,b;part=[idx[frozenset((a,b))]]
            while len(adj[cur])==2:
                nxt=next(v for v in adj[cur] if v!=prev);part.append(idx[frozenset((cur,nxt))]);prev,cur=cur,nxt
            if len(adj[cur])>=3 and cur!=a:paths.add(tuple(sorted(part)))
    return edges, sorted(paths,key=lambda p:(-sum(math.dist(*edges[i]) for i in p),p))

def optimize(model,segments,footprint_adapter=lambda g:g, max_access_increase_m=0.05, max_trials=80, allow_protected_directional_tradeoff=False):
    """Return best screened deletion candidate and evidence. Adapter preserves surveyed gate geometry.
    No new terminal endpoints or increased graph bridge length. Preserve separate dyke cells,
    mound enclosure, 15 m setback, nearest road proximity, reserve and gate openings.
    Directional access and operational route review remain mandatory HOLD.
    """
    original=shape(model['road_footprint']);site=next(Polygon(f['polygon']) for f in model['facilities'] if f['category']=='boundary');reserve=shape(model['future_reserve_polygon']) if model.get('future_reserve_polygon') else Polygon();blocks=battery_limits(model)
    protected=[d['id'] for d in model.get('dykes',[])]+[f['id'] for f in model['facilities'] if f['category'] in ('lpg_mound','lpg_shed','process_unit','lpg_pump','lpg_receipt','lpg_truck','lpg_wagon')];dykes={d['id'] for d in model.get('dykes',[])}
    nearest={k:g.distance(original) for k,g in blocks.items()};_,_,_,ends,bridge=graph_data(segments)
    edges,paths=removable_paths(segments);initial=build_adaptive_network(edges);baseline=footprint_adapter(initial[3]);
    if baseline.symmetric_difference(original).area>0.01:raise ValueError('Baseline road geometry mismatch; cannot prune')
    from emergency_access import review_emergency_access
    from resource_review import review_resources
    from oisd_review import review
    base_review=review(model);base_fails={g['id'] for g in base_review['gates'] if g['status'] in ('FAIL','CONDITIONAL_FAIL')}
    if any(k.startswith('BA-') for k in base_fails):
        return dict(baseline_area_m2=original.intersection(site).area,baseline_bridge_length_m=bridge,trials=[],best=None,status='REDESIGN_REQUIRED',reason='Mandatory block access fails; reposition facilities and add necessary shared intermediate roads before road deletion',block_access_failures=sorted(k for k in base_fails if k.startswith('BA-')))
    old_area=original.intersection(site).area; trials=[]; best=None
    old_sides={(r["id"],r["side"]):r["actual_m"] for r in side_clearance_report(model) if r["id"] in protected}
    # Prioritize largest potential savings, then combinations of two disjoint paths.
    choices={p for p in paths};choices.update(tuple(sorted(set(a)|set(b))) for a,b in itertools.combinations(paths,2) if not set(a)&set(b));choices=sorted(choices,key=lambda p:(-sum(math.dist(*edges[i]) for i in p),p))
    for deleted in choices[:max_trials]:
        ss=[s for i,s in enumerate(edges) if i not in deleted];row={'removed_indices':list(deleted),'removed_segments':[edges[i] for i in deleted],'status':'REJECT'}
        try:
            _,_,_,newends,newbridge=graph_data(ss)
            if newends!=ends or newbridge>bridge+1e-5:raise ValueError('New dead end or increased bridge length')
            # Fast reject if rough road cannot enclose mandatory blocks.
            from shapely.ops import unary_union
            rough=unary_union([LineString(s).buffer(4,cap_style=2) for s in ss]);rings=[Polygon(r) for p in ([rough] if rough.geom_type=='Polygon' else getattr(rough,'geoms',[])) if p.geom_type=='Polygon' for r in p.interiors]
            if any(not any(c.covers(blocks[k]) for c in rings) for k in protected):raise ValueError('Required dyke/mound loop lost')
            result=build_adaptive_network(ss);rd=footprint_adapter(result[3]);area=rd.intersection(site).area
            if area>=old_area-1e-5:raise ValueError('No road area saving')
            if rd.intersection(reserve).area>1e-5:raise ValueError('Reserve intrusion')
            if any(g.distance(rd)<15-1e-7 or g.distance(rd)>nearest[k]+max_access_increase_m for k,g in blocks.items()):raise ValueError('Setback or nearest access worsened')
            cells=[Polygon(r) for r in rd.interiors]
            for k in protected:
                if not any(c.covers(blocks[k]) and (k not in dykes or not any(c.covers(blocks[j]) for j in dykes-{k})) for c in cells):raise ValueError('Mandatory independent loop lost')
            candidate=copy.deepcopy(model);candidate['road_footprint']=mapping(rd);candidate['road_segments_m']=ss
            new_sides={(r['id'],r['side']):r['actual_m'] for r in side_clearance_report(candidate) if r['id'] in protected}
            losses=[dict(id=k[0],side=k[1],before_m=v,after_m=new_sides.get(k)) for k,v in old_sides.items() if v is not None and (new_sides.get(k) is None or new_sides[k]>v+0.05)]
            row['protected_directional_access_losses']=losses
            if losses and not allow_protected_directional_tradeoff:raise ValueError('Protected directional road access worsened; redesign or obtain explicit review')
            from future_land import apply as apply_future
            if candidate.get('terminal_siting'):apply_future(candidate)
            rr=review(candidate);fails={g['id'] for g in rr['gates'] if g['status'] in ('FAIL','CONDITIONAL_FAIL')}
            if fails-base_fails:raise ValueError('New engineering failures: '+','.join(sorted(fails-base_fails)))
            row.update(status='SCREENED_HOLD',area_m2=area,saving_m2=old_area-area,bridge_length_m=newbridge)
            if best is None or area<best['area_m2']:best=dict(area_m2=area,segments=ss,network=result,road=rd,model=candidate,review=rr,trial=row)
        except (ValueError,AssertionError,KeyError,TypeError) as e:row['reason']=str(e)[:300]
        trials.append(row)
    return dict(baseline_area_m2=old_area,baseline_bridge_length_m=bridge,trials=trials,best=best)
