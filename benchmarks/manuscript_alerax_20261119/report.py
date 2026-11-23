"""Generate the seven-arm comparison and the sensitivity readout from audited rows."""
import csv
import gzip
import json
from collections import Counter
from pathlib import Path
from statistics import median
import fit
s=json.loads((fit.OUT/'summary.json').read_text())
methods=s['methods'];g=s['groups']
def note(x,digits=3):return f'{x[0]:+.{digits}f} ({x[1]:+.{digits}f} to {x[2]:+.{digits}f})'
lines=['# AleRax added to the independent manuscript benchmark','',
       'AleRax 1.4.3 ran with two MrBayes 3.2.9 cold chains, using the same NJ start, JC alignment, species tree and mapping as the six archived methods. All seven fitted rates within each family. The extension was designed after the original six-arm results. The original six-arm design is archived separately. The AleRax evaluations cover the simulation cohorts.','',
       f"Of {s['expected']} scheduled AleRax fits, {s['short'].get('success',0)} passed the short-chain diagnostics. Longer chains qualified another {s['extended'].get('success',0)}. The final set included {s['status'].get('success',0)} qualified fits and {s['status'].get('convergence-flag',0)} completed fits with convergence flags. There were {s['status'].get('failed',0)} failures, {s['status'].get('partial',0)} partial fits, {s['status'].get('timeout',0)} timeouts and 0 missing families. All six earlier methods completed every family.",
       '','The primary estimate uses only families passing both the topology and scalar ESS diagnostics. All-complete estimates include flagged chains. Rows for models excluding transfer have structurally zero transfer calls. Transfer F1 is micro-averaged across strict gene-child and directional species-branch signatures. False T is the fraction of transfer-free MSC loci with any two-sided transfer. Direction recovery requires the documented donor and recipient in the correct order.','']
for subset in ['qualified','complete']:
    main=g['main'][subset];vertical=g['msc/vertical'][subset];pos=g['msc/transfer'][subset]
    lines += [f'## {subset.capitalize()} families','',
       f"The common cohort included {main['n']}/1,200 main, {vertical['n']}/200 vertical and {pos['n']}/200 replacement-transfer families.",'',
       '| Method | Mean RF ↓ | Correct root ↑ | Directional T F1 ↑ | TP/FP/FN | D F1 ↑ | L F1 ↑ | False T ↓ | Correct direction ↑ | Median wall s ↓ |',
       '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for m in methods:
        a=main['methods'][m]; v=vertical['methods'][m];p=pos['methods'][m]
        counts='/'.join(map(str,a['T2_counts']))
        lines.append(f"| {m.replace('_',' ')} | {a['rf']:.4f} | {a['root']:.1%} | {a['f1']:.3f} | {counts} | {a['D_f1']:.3f} | {a['L_f1']:.3f} | {v['fpr']:.1%} | {p['direction']:.1%} | {a['wall']:.3f} |")
    lines += ['', 'AleRax minus aioi DTLX, paired and stratified by generator and regime in 10,000 bootstrap draws. Intervals are percentile 95% intervals.',
              '',f"- Main-panel RF difference {note(main['paired']['rf'],5)} and strict transfer F1 difference {note(main['paired']['f1'])}.",
              f"- Coalescent-control false transfer fraction difference {note(vertical['paired']['fpr'])} and difference in recovery of the documented direction {note(pos['paired']['direction'])}.",'']
    msc=g['msc'][subset]
    lines+= [f"Across all {msc['n']} matched coalescent families, strict directional transfer micro-F1 was {msc['methods']['AleRax_DTL']['f1']:.3f} for AleRax and {msc['methods']['aioi_DTLX']['f1']:.3f} for aioi DTLX. The paired difference was {note(msc['paired']['f1'])}. On the positive families alone the respective false event counts were {pos['methods']['AleRax_DTL']['T2_counts'][1]} and {pos['methods']['aioi_DTLX']['T2_counts'][1]}.",'']
    for m in ['AleRax_DTL','aioi_DTLX','aioi_DTL','GeneRax_DTL']:
        a=main['methods'][m];lines.append(f"- {m.replace('_',' ')} median pipeline CPU {a['cpu']:.3f} s, observed process peak RSS {a['rss']:.2f} MiB.")
    a=main['methods']['AleRax_DTL'];v=vertical['methods']['AleRax_DTL'];p=pos['methods']['AleRax_DTL']
    lines+=['',f"Averaging event counts over the 64 posterior draws before computing micro-F1 yields {a['sample_f1']:.3f}, versus {a['f1']:.3f} for majority-supported events. A single random history has estimated vertical false-call probability {v['sample_fpr']:.1%} and correct-direction probability {p['sample_direction']:.1%}. The corresponding majority values are {v['fpr']:.1%} and {p['direction']:.1%}. Draws within a family are dependent.",'']
with gzip.open(fit.OUT/'family-metrics.csv.gz','rt') as f:rows=list(csv.DictReader(f))
lines+=['## Diagnostics and interpretation','',
       'The initial two chains ran for 12,000 generations each. Only nine of the first 96 families met the prespecified diagnostic bounds. Before comparing any inferred events or trees to truth, we locked an extension to 96,000 generations per chain for diagnostic failures. Both stages have the same 25% burn-in, 180 retained trees per chain, 64 sampled histories, majority rule and combined 120 s budget. Short and extended wall times are added. Peak RSS is the maximum of the separately measured native executables, excluding the shared Python driver. Single-run timing comparisons with the six archived arms are descriptive.','']
for group in ('main/undated_forward','main/finite_time_asymmetree','msc/vertical','msc/transfer'):
    d=g[group];lines.append(f"- In {group}, {d['qualified']['n']}/{d['planned']} families met the diagnostic criteria and {d['complete']['n']} completed.")
lines+=['','### Coalescent conditions','']
cells=sorted(k for k in g if k.startswith('msc/') and k.count('/')==2)
lines+=['| Method | '+' | '.join(k.removeprefix('msc/')+' (n='+str(g[k]['qualified']['n'])+')' for k in cells)+' |',
        '| --- | '+' | '.join('---:' for _ in cells)+' |']
for m in methods:
    vals=[g[k]['qualified']['methods'][m]['fpr' if k.endswith('/vertical') else 'direction'] for k in cells]
    lines.append('| '+m.replace('_',' ')+' | '+' | '.join(f'{v:.1%}' for v in vals)+' |')
lines+=['','Values give the false-transfer fraction on vertical families (lower is better) and correct-direction recovery on positive families (higher is better).']
lines+=['','The majority rule can discard uncertain transfer calls. Its false-call and sensitivity rates combine the fitted model with this reporting rule. A random sampled history helps distinguish this effect. Exact direction recovery on the coalescent panel tests a single terminal replacement between distant branches. The data do not identify which component of the model caused any remaining difference.','',
       '![Figure 8. Seven-method comparison](validation/manuscript-alerax-20261119/figures/figure8.png)','',
       '[Evaluation rules](../benchmarks/manuscript_alerax_20261119/design.md) · [Convergence extension](../benchmarks/manuscript_alerax_20261119/extension.md) · [Posterior-draw sensitivity](../benchmarks/manuscript_alerax_20261119/secondary.md) · [Measurements and receipts](validation/manuscript-alerax-20261119/) · [Original six arms](manuscript_confirmation_20261119.md)',
       '', '[AleRax paper](https://doi.org/10.1093/bioinformatics/btae162) · [MrBayes paper](https://doi.org/10.1093/sysbio/sys029)','']
(fit.ROOT/'docs/manuscript_alerax_20261119.md').write_text('\n'.join(lines))
