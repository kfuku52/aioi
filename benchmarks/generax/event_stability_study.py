"""Second prospective study: guard D and T separately, keep negative v2 control."""
import argparse
import copy
from pathlib import Path
import fair_compare as f
import event_improvement_study as study
import event_improvement_analysis as analysis
from event_decoder_study import select
from event_confidence_study import frozen,stamp
BASE=f.ROOT/'benchmarks/results/dtlx-stability-20261027'
METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DTL','aioi_DTLX_ML','aioi_DTLX_before','aioi_DTLX_rejected','aioi_DTLX_after')

def register(base):
    old=f.ROOT/'benchmarks/results/dtlx-decoder-20261027'
    design=copy.deepcopy(f.read(f.ROOT/'benchmarks/generax/event_protocols/decoder_20261027.json'))
    design.update(schema='aioi-event-stability-study-1',calibration_seed=2026102707,confirmation_seed=2026102797,
                  calibration_families_per_regime=6,calibration_stress_families=8,
                  confirmation_families_per_regime=4,confirmation_stress_families=24,confirmation_methods=METHODS,
                  extra_engines={'rejected':str(f.ROOT/'build-event-decoder-20261027/aioi')},
                  timing='serial whole command, one warmup and three cyclic repeats; rotation balanced across families, not all8 positions per family',
                  scope='Second development iteration after negative120-family v2 confirmation. All v2 outputs retained. Fresh44 calibration and48 confirmation families; primary emphasis24 stress families. Smaller main cohort is a pilot, not equally powered to the earlier96-family main cohort.')
    design.pop('amendment',None)
    choices=[dict(name='aioi_DTL',engine='before',model='aioi_DTL',mode='off',penalty=0.),
             dict(name='aioi_DTLX_ML',engine='before',model='aioi_DTLX',mode='off',penalty=0.),
             dict(name='aioi_DTLX_before',engine='before',model='aioi_DTLX',mode='conditional',penalty=1.),
             dict(name='aioi_DTLX_rejected',engine='rejected',model='aioi_DTLX',mode='conditional',penalty=0.,decoder='sampled',candidates=128,x_beta=1.,selectable=False)]
    for penalty in (1.,2.):
        for margin in (0.,.03):
            for beta in (1.,2.):
                choices.append(dict(name=f'stable_p{penalty:g}_m{margin:g}_b{beta:g}',engine='after',model='aioi_DTLX',mode='conditional',penalty=penalty,decoder='sampled',candidates=128,x_beta=beta,stability=margin))
    design['calibration_variants']=choices;design['confirmation_variants']={v['name']:v for v in choices[:4]}
    design['calibration_grid'].update(x_penalty=[1.,2.],x_beta=[1.,2.],stability=[0.,.03])
    frozen(base/'design.json',design)
    frozen(f.ROOT/'benchmarks/generax/fair_event_stability_20261027_suite.json',dict(schema='aioi-event-study-scope-1',design=str(base/'design.json'),methods=METHODS,calibration_families=44,confirmation_families=48,calibration_measurements=528,confirmation_measurements=1152,confirmation_warmups=384))
    standing=copy.deepcopy(f.read(f.ROOT/'benchmarks/generax/fair_event_decoder_20261027_regression_suite.json'));standing.update(description='D/T stability constraint default-off regression; unchanged112 inputs/20 families.',timing_epoch='event-stability-20261027-fresh-v1')
    frozen(f.ROOT/'benchmarks/generax/fair_event_stability_20261027_regression_suite.json',standing)

def generate(base):
    study.generate(base)
    new={phase:{f.sha(d['alignment']) for d in f.read(base/phase/'datasets.json')} for phase in ('calibration','confirmation')}
    sources=[f.ROOT/'benchmarks/results/dlx-six-20261025-main/datasets.json']
    for root in ('dtlx-improvement-20261026','dtlx-decoder-20261027'):
        sources += [f.ROOT/'benchmarks/results'/root/phase/'datasets.json' for phase in ('calibration','confirmation')]
    checked=[]
    for path in sources:
        hashes={f.sha(d['alignment']) for d in f.read(path)}
        if any(hashes&v for v in new.values()):raise ValueError('Historical input overlap')
        checked.append(dict(source=str(path),inputs=len(hashes),overlap=0))
    frozen(base/'historical-separation.json',dict(status='passed',new_splits={k:len(v) for k,v in new.items()},historical=checked,overlap=0))

def main():
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['register','generate','calibration','select','confirmation','analyze']);o=p.parse_args();base=BASE
    if o.phase=='register':register(base)
    elif o.phase=='generate':generate(base)
    elif o.phase in ('calibration','confirmation'):study.execute(base,f.ROOT/'build-event-decoder-before-20261027/aioi',f.ROOT/'build-event-stability-20261027/aioi',f.ROOT/'.bench-deps/GeneRax-2.1.3/build-release-fixed-dlx-20261025/bin/generax',o.phase)
    else:
        phase='calibration' if o.phase=='select' else 'confirmation';rows,protocol,audit=analysis.collect(base,phase)
        if o.phase=='select':select(base,rows,protocol)
        else:analysis.summarize(base,rows,protocol,audit)
if __name__=='__main__':main()
