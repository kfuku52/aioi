"""Outside timing: independently recompute scalar/root-mixture likelihoods."""
import argparse
import math
from pathlib import Path
import numpy as np
import fair_compare as f
from event_improvement_study import BASE
from event_counts import CountInside,shape


def audit(base,phase):
    freeze=f.read(base/'native-source-freeze.json')
    for name,digest in freeze['files'].items():
        if f.sha(f.ROOT/name)!=digest:raise ValueError('Native source/contract changed: '+name)
    rows=f.read(base/phase/'execution/parsed.json');selection=f.read(base/'selection.json');selected=selection['selected']['name'] if phase=='calibration' else 'aioi_DTLX_after'
    checked=[];errors=[]
    for r in rows:
        if r['status']!='success' or r['repetition']!=0 or r['method']!=selected:continue
        run=f.read(r['run_path']);state=run['reconciliation_state'];post=run['event_inference']
        args=dict(species=state['species_tree'],mapping=state['mapping'],rates={x:state[x] for x in ('duplication','transfer','loss')},detection=state['detection'],origin=state['origin'])
        primary=CountInside(**args).evaluate(shape(state['gene_tree']),state['eta'])['log_likelihood']
        errors.append(abs(primary-state['log_reconciliation']))
        args['rates']=post['rates'];kernel=CountInside(**args)
        ll=[]
        for root in post['roots']:
            g=shape(root['gene_tree_newick']);value=kernel.q@kernel.inside(g,post['eta'])
            if not np.all(np.isfinite(value)):raise ValueError('Nonfinite independent inside')
            # Exact zero at a structurally infeasible root is a valid mixture
            # component, not a numerical failure or a discarded data family.
            ll.append(-math.inf if value[0]==0 else kernel.evaluate(g,post['eta'])['log_likelihood'])
        ll=np.array(ll)
        z=np.logaddexp.reduce(ll);weights=np.exp(ll-z)
        error=max(abs(weights-np.array([root['weight'] for root in post['roots']])))
        errors.extend([float(error),abs(z-post['penalty']*post['eta']-post['root_marginal_objective'])])
        if max(errors)>1e-7:raise ValueError(('Independent native/root objective differs',r['dataset'],max(errors)))
        checked.append(dict(dataset=r['dataset'],roots=len(ll),weight_max_error=float(error)))
    equality=[]
    if phase=='calibration':
        before={r['dataset']:r for r in rows if r['method']=='aioi_DTLX_before' and r['status']=='success'}
        for r in rows:
            if r['method']=='candidate_off_p0' and r['status']=='success' and r['dataset'] in before:
                if r['scientific_hash']!=before[r['dataset']]['scientific_hash']:raise ValueError('New opt-out output changed')
                equality.append(r['dataset'])
    result=dict(status='passed',phase=phase,independent_selected_states=len(checked),root_likelihoods=sum(x['roots'] for x in checked),
                max_scalar_or_weight_error=max(errors,default=0.),selected_state_checks=checked,default_old_new_exact_cases=equality,
                native_source_files=len(freeze['files']),original_bundle_hashes_checked=freeze['original_bundle_hashes_checked'])
    f.dump(base/phase/'independent-audit.json',result);print({k:v for k,v in result.items() if k not in ('selected_state_checks','default_old_new_exact_cases')})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['calibration','confirmation']);p.add_argument('--directory',type=Path,default=BASE);o=p.parse_args();audit(o.directory.resolve(),o.phase)
