"""Post-timing audit of new decoder contracts and selected utility."""
from collections import Counter
from pathlib import Path
import argparse
import math
import fair_compare as f
from event_improvement_audit import audit
from event_accuracy import native_events,key

def verify(base,phase):
    audit(base,phase)
    protocol=f.read(base/phase/'execution/protocol.json');rows=f.read(base/phase/'execution/parsed.json');counts=Counter();maxerr=0.
    choices={v['name']:v for v in protocol['choices']}
    for row in rows:
        if row['status']!='success' or not row.get('run_path'):continue
        v=choices[row['method']]
        if v.get('decoder')!='sampled':continue
        doc=f.read(row['run_path']);p=doc['event_inference'];pred=native_events(p['reconciliation_document']);utility=0.
        if p['decoder']!='sampled' or p['candidate_posterior_samples']!=v['candidates'] or p['x_beta']!=v['x_beta']:raise ValueError('New decoder controls differ')
        candidates=p['candidate_utilities'];chosen=candidates[p['selected_candidate']]
        if len(candidates)!=p['candidate_viterbi_histories']+v['candidates'] or chosen['root']!=p['selected_root']:raise ValueError('Candidate pool differs')
        if sum(c['source']=='posterior_sample' for c in candidates)!=v['candidates']:raise ValueError('Missing proposal draw')
        for kind in ('D','T2','X'):
            selected=[x for x in p['supports'] if x['selected'] and x['feature'][0]==kind]
            if {key(x['feature'][1:]) for x in selected}!=set(pred[kind]):raise ValueError('Document/support features differ')
            nc=len(selected);b2=v['x_beta']**2 if kind=='X' else 1.
            value=p['empty_event_draws'].get(kind,0) if not nc else 0.
            for x in selected:
                if sum(h for n,h in x['counts_by_event_total'])!=x['count']:raise ValueError('Joint event/count histogram differs')
                for n,h in x['counts_by_event_total']:value+=(1+b2)*h/(b2*n+nc)
            utility+=value/p['draws']
        for x in p['supports']:
            if abs(x['count']/p['draws']-x['probability'])>1e-14:raise ValueError('Support normalization differs')
            if x['feature'][0]=='X':
                _,outer,raw,joined,remaining=x['feature']
                if set(remaining)!=set(outer)-set(joined):raise ValueError('X remainder bug recurred')
                if x['count']>0:counts['positive_X_signatures']+=1
        err=abs(utility-chosen['utility']);maxerr=max(maxerr,err)
        if err>1e-12 or utility<max(x['utility'] for x in candidates if x.get('stability_feasible',True))-1e-12:raise ValueError('Independent selected utility differs')
        constraint=p.get('stability_constraint')
        if constraint:
            if not chosen['stability_feasible']:raise ValueError('Constraint selected infeasible candidate')
            reference=candidates[constraint['reference_candidate']]
            if reference['source']!='viterbi' or not reference['stability_feasible']:raise ValueError('Reference not feasible Viterbi history')
            for axis,kind in enumerate(('D','T2')):
                selected=[x for x in p['supports'] if x['selected'] and x['feature'][0]==kind]
                expected=sum(x['probability'] for x in p['supports'] if x['feature'][0]==kind)
                denominator=len(selected)+expected
                score=2*sum(x['probability'] for x in selected)/denominator if denominator else 1.
                if abs(score-chosen['D_T_stability'][axis])>1e-12 or score+constraint['margin']+1e-12<constraint['reference_D_T'][axis]:raise ValueError('Independent D/T protection differs')
            counts['D_T_stability_constraints']+=1
        counts['sampled_decoder_outputs']+=1
        counts['posterior_candidate_selected']+=chosen['source']=='posterior_sample'
        counts['viterbi_candidate_selected']+=chosen['source']=='viterbi'
    out=dict(status='passed',phase=phase,checks=dict(counts),max_expected_utility_error=maxerr,independent_likelihood_audit=f.sha(base/phase/'independent-audit.json'))
    f.dump(base/phase/'decoder-audit.json',out);print(out)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['calibration','confirmation']);p.add_argument('--directory',type=Path,required=True);o=p.parse_args();verify(o.directory.resolve(),o.phase)
