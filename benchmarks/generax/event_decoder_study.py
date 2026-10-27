"""Prospective sampled legal-history decoder study; never select on confirmation."""
import argparse
import copy
from pathlib import Path
import numpy as np
import fair_compare as f
import event_improvement_study as study
import event_improvement_analysis as analysis
from event_confidence_study import frozen,stamp

BASE=f.ROOT/'benchmarks/results/dtlx-decoder-20261027'
METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DTL','aioi_DTLX_ML','aioi_DTLX_before','aioi_DTLX_after')

def register(base):
    design=copy.deepcopy(f.read(f.ROOT/'benchmarks/generax/event_protocols/improvement_20261026.json'))
    design.update(schema='aioi-legal-sampled-decoder-study-1',registered_date_jst='2026-10-27',calibration_seed=2026102701,confirmation_seed=2026102781,
                  repetitions=3,confirmation_methods=METHODS,
                  timing='serial whole command including posterior + independent legal candidate draws; three cyclic repeats, one warmup; rotation balanced across families; no concurrent build/test/analysis')
    variants=[dict(name='aioi_DTL',engine='before',model='aioi_DTL',mode='off',penalty=0.),
              dict(name='aioi_DTLX_ML',engine='before',model='aioi_DTLX',mode='off',penalty=0.),
              dict(name='aioi_DTLX_before',engine='before',model='aioi_DTLX',mode='conditional',penalty=1.)]
    for penalty in (0.,.5):
        for beta in (1.,2.,4.):
            variants.append(dict(name=f'sampled_p{penalty:g}_b{beta:g}',engine='after',model='aioi_DTLX',mode='conditional',penalty=penalty,decoder='sampled',candidates=128,x_beta=beta))
    variants.append(dict(name='corrected_viterbi_p1',engine='after',model='aioi_DTLX',mode='conditional',penalty=1.))
    design['calibration_grid'].update(mode=['conditional'],x_penalty=[0.,.5],x_beta=[1.,2.,4.],decoder=['sampled'],candidates=128)
    design['calibration_variants']=variants
    design['confirmation_variants']={v['name']:v for v in variants[:3]}
    # All controls use the new-source matched before build. Untuned ML is shown
    # beside the last opt-in proposal so recall losses cannot be hidden.
    design['selection']=dict(minimum_completion=1.,D_recall_margin=.03,X_recall_margin=0.,T2_F1_margin=.02,selectivity_margin=0.,
                             groups=['IID','DCSstress','per_regime_with_at_least_5_true_events'],
                             recall_reference='maximum of opt-in v1 and unpenalized ML in each group',
                             primary='strict_T2_F1 among qualified sampled candidates',
                             tie_break='X recall, low-DCS selectivity, D recall, lower penalty, lower beta',
                             if_no_guard_eligible='minimum summed guard shortfall, then primary; explicitly unqualified, experimental only')
    design.pop('amendment',None)
    frozen(base/'design.json',design)
    frozen(f.ROOT/'benchmarks/generax/fair_event_decoder_20261027_suite.json',dict(schema='aioi-event-study-scope-1',design=str(base/'design.json'),methods=METHODS,calibration_families=44,confirmation_families=120,confirmation_warmups=840,confirmation_measurements=2520))
    standing=copy.deepcopy(f.read(f.ROOT/'benchmarks/generax/fair_event_improvement_20261026_final_regression_suite.json'))
    standing.update(description='Sampled event decoder opt-out regression; original112 inputs/20 families; all five methods fresh.',timing_epoch='event-decoder-20261027-fresh-v1')
    frozen(f.ROOT/'benchmarks/generax/fair_event_decoder_20261027_regression_suite.json',standing)


def generate(base):
    study.generate(base)
    phases={p:{f.sha(d['alignment']) for d in f.read(base/p/'datasets.json')} for p in ('calibration','confirmation')}
    historic=[]
    for path in (f.ROOT/'benchmarks/results/dlx-six-20261025-main/datasets.json',
                 f.ROOT/'benchmarks/results/dtlx-improvement-20261026/calibration/datasets.json',
                 f.ROOT/'benchmarks/results/dtlx-improvement-20261026/confirmation/datasets.json'):
        hashes={f.sha(d['alignment']) for d in f.read(path)}
        if any(hashes&v for v in phases.values()):raise ValueError('New input overlaps historical cohort')
        historic.append(dict(source=str(path),inputs=len(hashes),overlap=0))
    frozen(base/'historical-separation.json',dict(status='passed',historical=historic,new_splits={p:len(v) for p,v in phases.items()},overlap=0))


def covariance(rows,baseline):
    values=[]
    for row in rows:
        ds=baseline[row['dataset']]['duplications'];present={f.digest(x['signature']) for x in row['duplications']}
        c=np.array([x['confidence'] for x in ds]);removed=np.array([f.digest(x['signature']) not in present for x in ds],float)
        values.append(float(np.mean((removed-removed.mean())*(c.mean()-c))) if ds else 0.)
    return float(np.mean(values)) if values else 0.


def select(base,rows,protocol):
    choices={v['name']:v for v in protocol['choices']};n=len(protocol['datasets']);rule=protocol['design']['selection']
    by={name:{r['dataset']:r for r in rows if r['method']==name and r['status']=='success'} for name in choices}
    groups=dict(IID={d['id'] for d in protocol['datasets'] if d['regime']!='DCSstress'},DCSstress={d['id'] for d in protocol['datasets'] if d['regime']=='DCSstress'})
    groups.update({regime:{d['id'] for d in protocol['datasets'] if d['regime']==regime} for regime in protocol['design']['regimes'] if regime!='DCSstress'})
    tables=[]
    for name,v in choices.items():
        if v.get('decoder')!='sampled' or not v.get('selectable',True):continue
        violation=max(0.,1-len(by[name])/n);gs={}
        for group,ids in groups.items():
            common=ids & by[name].keys() & by['aioi_DTLX_before'].keys() & by['aioi_DTLX_ML'].keys() & by['aioi_DTL'].keys()
            candidates=[by[name][d] for d in sorted(common)]
            events={k:analysis.pooled(candidates,k) for k in analysis.KINDS};shortfalls=[]
            controls={m:{k:analysis.pooled([by[m][d] for d in sorted(common)],k) for k in analysis.KINDS} for m in ('aioi_DTLX_before','aioi_DTLX_ML')}
            for kind in ('D','X'):
                if events[kind]['true_events']<5:continue
                reference=max(controls[m][kind]['recall'] for m in controls)
                shortfalls.append(max(0.,reference-events[kind]['recall']-rule[kind+'_recall_margin']))
            selectivity=covariance(candidates,by['aioi_DTL'])
            if group in ('IID','DCSstress'):
                if events['T2']['true_events']>=5:shortfalls.append(max(0.,controls['aioi_DTLX_before']['T2']['F1']-events['T2']['F1']-rule['T2_F1_margin']))
                shortfalls.append(max(0.,covariance([by['aioi_DTLX_before'][d] for d in sorted(common)],by['aioi_DTL'])-selectivity))
            violation+=sum(shortfalls)
            gs[group]=dict(families=len(common),events=events,selectivity=selectivity,guard_shortfall=sum(shortfalls))
        allrows=list(by[name].values());table=dict(variant=v,completion=len(allrows)/n,guard_violation=violation,qualified=violation<1e-12,groups=gs,events={k:analysis.pooled(allrows,k) for k in analysis.KINDS})
        tables.append(table)
    def ordering(t):
        e=t['events'];v=t['variant']
        return (t['guard_violation'],-(e['T2']['F1'] or 0),-(e['X']['recall'] or 0),-sum(x['selectivity'] for x in t['groups'].values()),-(e['D']['recall'] or 0),v['penalty'],v['x_beta'])
    chosen=min(tables,key=ordering)
    frozen(base/'selection.json',dict(frozen_at=stamp(),selected=chosen['variant'],qualified_on_calibration=chosen['qualified'],candidates=tables,rule=rule,engines=protocol['engines'],calibration_inventory_sha256=f.sha(base/'calibration/execution/results.json'),design_sha256=f.sha(base/'design.json'),scope='Confirmation inference not started; no retuning after confirmation'))
    print(dict(selected=chosen['variant'],qualified=chosen['qualified'],shortfall=chosen['guard_violation'],events=chosen['events']),flush=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['register','generate','calibration','select','confirmation','analyze']);p.add_argument('--directory',type=Path,default=BASE)
    p.add_argument('--before',type=Path,default=f.ROOT/'build-event-decoder-before-20261027/aioi');p.add_argument('--aioi',type=Path,default=f.ROOT/'build-event-decoder-20261027/aioi');p.add_argument('--generax',type=Path,default=f.ROOT/'.bench-deps/GeneRax-2.1.3/build-release-fixed-dlx-20261025/bin/generax');o=p.parse_args();b=o.directory.resolve()
    if o.phase=='register':register(b)
    elif o.phase=='generate':generate(b)
    elif o.phase in ('calibration','confirmation'):study.execute(b,o.before.resolve(),o.aioi.resolve(),o.generax.resolve(),o.phase)
    else:
        phase='calibration' if o.phase=='select' else 'confirmation';rows,protocol,audit=analysis.collect(b,phase)
        if o.phase=='select':select(b,rows,protocol)
        else:analysis.summarize(b,rows,protocol,audit)

if __name__=='__main__':main()
