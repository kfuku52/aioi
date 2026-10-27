"""Posthoc diagnostic of mathematical X ceilings and DCS/accuracy tradeoffs.

No model selection or setting changes. Uses the frozen confirmation outputs.
"""
from pathlib import Path
import fair_compare as f
from event_stability_study import BASE,METHODS

def main():
    summary=f.read(BASE/'confirmation/summary.json');rows=f.read(BASE/'confirmation/execution/parsed.json');out={}
    for panel in ('IID','DCSstress','all'):
        rr=[r for r in rows if r['repetition']==0 and r['method']=='aioi_DTLX_after' and r['status']=='success' and (panel=='all' or (r['regime']=='DCSstress')==(panel=='DCSstress'))]
        zero=[r for r in rr if r['eta']==0]
        if any(r['events']['X']['predicted_events'] for r in zero):raise ValueError('X event at eta zero')
        bands={}
        for method in METHODS:
            nodes=summary['selectivity'][panel][method]['nodes'];bb={}
            for name,test in [('0',lambda c:c==0),('(0,.5)',lambda c:0<c<.5),('[.5,1]',lambda c:c>=.5)]:
                nn=[n for n in nodes if test(n['confidence'])]
                bb[name]=dict(nodes=len(nn),true_D=sum(n['correct'] for n in nn),false_D=sum(not n['correct'] for n in nn),removed_true_D=sum(n['correct'] and n['removed'] for n in nn),removed_false_D=sum(not n['correct'] and n['removed'] for n in nn))
            bands[method]=bb
        out[panel]=dict(families=len(rr),eta_zero_families=len(zero),eta_zero_with_true_X=sum(r['events']['X']['true_events']>0 for r in zero),true_X_total=sum(r['events']['X']['true_events'] for r in rr),true_X_forced_missed_at_eta_zero=sum(r['events']['X']['FN'] for r in zero),true_X_total_missed=sum(r['events']['X']['FN'] for r in rr),DCS_bands=bands)
    states={};numeric_checks=0
    for row in rows:
        if row['status']!='success' or not row.get('run_path'):continue
        run=f.read(row['run_path'])
        digest=f.digest({name:run.get(name) for name in ('model','scores','reconciliation_state','event_inference')})
        identity=(row['dataset'],row['method'])
        if identity in states and states[identity]!=digest:raise ValueError('Scientific numeric state differs across timing repeats')
        states[identity]=digest;numeric_checks+=1
    result=dict(numeric_repeat_outputs=numeric_checks,numeric_repeat_states=len(states),scope='Posthoc description, no retuning or causal intervention. Eta0 gives an exact X detection ceiling under the fixed fitted model; this is not a diagnosis of why eta fitted zero.',panels=out)
    f.dump(f.ROOT/'docs/validation/event-stability-20261027/diagnostics.json',result);print({p:{k:v for k,v in t.items() if k!='DCS_bands'} for p,t in out.items()})
if __name__=='__main__':main()
