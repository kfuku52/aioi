"""Family paired bootstrap; never treat sites or starting trees as families."""
import argparse,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from dtlx_generate import dump


def interval(values,rng):
    if len(values)<2:return [None,None]
    a=np.array(values);means=a[rng.integers(len(a),size=(10000,len(a)))].mean(axis=1)
    return np.quantile(means,[.025,.975]).tolist()


def comparison(rows,first,second,rng):
    a={r['dataset']:r for r in rows if r['method']==first};b={r['dataset']:r for r in rows if r['method']==second}
    pairs=[(a[k],b[k]) for k in sorted(a.keys()&b.keys()) if a[k]['status']=='success' and b[k]['status']=='success']
    if not pairs:return dict(pairs=0)
    def mean(axis):return float(np.mean([x['metrics'][axis] for x,y in pairs])),float(np.mean([y['metrics'][axis] for x,y in pairs]))
    groups=defaultdict(list)
    for x,y in pairs:groups[x['family']].append(y['metrics']['unrooted_rf_normalized']-x['metrics']['unrooted_rf_normalized'])
    rf=mean('unrooted_rf_normalized');rooted=mean('rooted_rf_normalized');roots=mean('root_correct')
    delta=[y['metrics']['unrooted_rf_normalized']-x['metrics']['unrooted_rf_normalized'] for x,y in pairs]
    return dict(first=first,second=second,pairs=len(pairs),independent_families=len(groups),RF_first=rf[0],RF_second=rf[1],RF_delta=rf[1]-rf[0],RF_delta_family_bootstrap_95=interval([np.mean(v) for v in groups.values()],rng),rooted_RF_first=rooted[0],rooted_RF_second=rooted[1],root_accuracy_first=roots[0],root_accuracy_second=roots[1],second_wins=sum(v<-1e-12 for v in delta),ties=sum(abs(v)<=1e-12 for v in delta),second_losses=sum(v>1e-12 for v in delta),median_wall_ratio=float(np.median([y['wall_seconds']/x['wall_seconds'] for x,y in pairs])),eta_median=float(np.median([y['estimated_model']['eta'] or 0 for x,y in pairs])),eta_zero=sum((y['estimated_model']['eta'] or 0)<1e-5 for x,y in pairs),T_first_median=float(np.median([x['estimated_model']['dtl_parameters']['transfer'] for x,y in pairs])),T_second_median=float(np.median([y['estimated_model']['dtl_parameters']['transfer'] for x,y in pairs])),objective_delta_min=float(min(y['scores']['objective_value']-x['scores']['objective_value'] for x,y in pairs)))


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args();base=o.directory.resolve();rows=json.loads((base/'results.json').read_text());rng=np.random.default_rng(20261055)
    groups=defaultdict(list)
    for r in rows:groups[r['condition']].append(r)
    cells={k:comparison(v,'DTL','DTLX',rng) for k,v in sorted(groups.items())}
    by_eta={str(eta):comparison([r for r in rows if r['suite']=='X1' and r['eta_true']==eta],'DTL','DTLX',rng) for eta in sorted({r['eta_true'] for r in rows if r['suite']=='X1'})}
    biological={suite:comparison([r for r in rows if r['suite']==suite],'DTL','DTLX',rng) for suite in ['MSC','MLMSC']}
    old=comparison(rows,'DTLX_before','DTLX',rng);oracle=comparison(rows,'DTL','DTLX_known_eta',rng)
    datasets={d['id']:d for d in json.loads((base/'datasets.json').read_text())};visible_hgt=[]
    for r in rows:
        if r['suite']!='X1' or r['status']!='success' or r['method'] not in ['DTL','DTLX']:continue
        events=json.loads((Path(datasets[r['dataset']]['directory'])/'history.json').read_text())['events']
        if not any(e['event']=='T' and e.get('observed_children')==2 for e in events):continue
        visible_hgt.append(dict(dataset=r['dataset'],family=r['family'],method=r['method'],eta_true=r['eta_true'],eta_estimated=r['estimated_model']['eta'],transfer_estimated=r['estimated_model']['dtl_parameters']['transfer']))
    dump(base/'visible-HGT-rate-diagnostic.json',visible_hgt)
    result=dict(status_counts=dict(Counter(r['status'] for r in rows)),runs=len(rows),inputs=len(datasets),cells=cells,by_eta=by_eta,biological=biological,new_vs_before_X=old,known_eta_extra_information=oracle,visible_HGT_zero_T_by_method={m:dict(runs=sum(r['method']==m for r in visible_hgt),zero_T=sum(r['method']==m and r['transfer_estimated']<1e-5 for r in visible_hgt)) for m in ['DTL','DTLX']},statistics='10,000 paired family bootstrap draws; paired sites/start/eta draws are grouped by original H. Eta subsets descriptive. No eta-zero LRT or confidence interval for eta.',truth='G. H metrics kept separate and never used to choose solutions. Known eta is diagnostic with extra information, excluded from primary claim.')
    dump(base/'analysis.json',result);print(json.dumps({k:v for k,v in result.items() if k!='cells'},indent=2))

if __name__=='__main__':main()
