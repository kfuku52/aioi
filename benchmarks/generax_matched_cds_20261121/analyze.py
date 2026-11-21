"""Family-paired scoring and stratified intervals for the shared coding benchmark."""
import csv
import gzip
import json
from collections import Counter, defaultdict
from itertools import combinations, product

from search import HERE, METHODS, OUT, TYPES, records, rowkey
from trees import parse, summary
from verify_shared_cds import source_check

import numpy as np

EVENTS = ('D', 'T2', 'Lobs', 'X')
MODES = ('controlled', 'ml')
ARM_KEYS = ('family', 'type', 'method', 'mode')
STRATA = ('generator', 'regime')
STATUS = ('success', 'partial', 'failed', 'timeout', 'output-error', 'missing')
METRICS = ('root', 'rf', 'exact', 'D_f1', 'T2_f1', 'Lobs_f1', 'X_f1', 'T2_fpr', 'wall', 'cpu', 'rss')
B = 4000
TYPE_NAME = {'aa': 'Protein', 'dna': 'DNA', 'codon': 'Codon'}


def dumpcsv(path, rows):
    op = gzip.open if path.suffix == '.gz' else open
    with op(path, 'wt', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def score(c, r):
    out = {k: r[k] for k in (*ARM_KEYS, 'status')}
    out.update({k: c[k] for k in (*STRATA, 'condition', 'rep')})
    stages = r['stages']
    cpu = [s['cpu'] for s in stages]
    rss = [s['rss'] for s in stages if s['rss'] is not None]
    out.update(wall=sum(s['wall'] for s in stages),
               cpu=sum(cpu) if cpu and None not in cpu else None,
               rss=max(rss) / 2**20 if rss else None)
    for k in ('rf', 'root', 'exact', 'T2_negative', 'T2_false_call'):
        out[k] = None
    for ev in EVENTS:
        for k in ('tp', 'fp', 'fn'):
            out[ev+'_'+k] = None
    if r['status'] == 'success':
        a, b = summary(parse(c['true_tree'])), summary(parse(r['tree']))
        assert a[0] == b[0] and len(a[2]) == len(b[2]) == len(a[0]) - 3
        out.update(rf=len(a[2] ^ b[2]) / (2 * len(a[2])), root=int(a[3] == b[3]),
                   exact=int(a[2] == b[2]), T2_negative=int(not c['truth']['T2']),
                   T2_false_call=int(not c['truth']['T2'] and bool(r['events']['T2'])))
        for ev in EVENTS:
            t, p = Counter(c['truth'][ev]), Counter(r['events'][ev])
            out[ev+'_tp'] = (t & p).total()
            out[ev+'_fn'] = (t - p).total()
            out[ev+'_fp'] = (p - t).total()
    return out


def ratio(a, b):
    return a / b if b else None


def aggregate(rows):
    result = {'n': len(rows)}
    for k in ('rf', 'root', 'exact'):
        result[k] = float(np.mean([r[k] for r in rows])) if rows else None
    result['root_hits'] = sum(r['root'] for r in rows)
    for e in EVENTS:
        tp, fp, fn = [sum(r[e+'_'+k] for r in rows) for k in ('tp','fp','fn')]
        result.update({e+'_tp':tp, e+'_fp':fp, e+'_fn':fn, e+'_f1':ratio(2*tp, 2*tp+fp+fn),
                       e+'_precision':ratio(tp,tp+fp), e+'_recall':ratio(tp,tp+fn)})
    neg = sum(r['T2_negative'] for r in rows)
    false = sum(r['T2_false_call'] for r in rows)
    result.update(T2_neg=neg, T2_false=false, T2_fpr=ratio(false,neg))
    for k in ('wall','cpu','rss'):
        values = [r[k] for r in rows if r[k] is not None]
        result[k] = float(np.median(values)) if values else None
    return result


def resample(rows, rng):
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        groups[tuple(r[k] for k in STRATA)].append(i)
    return np.concatenate([rng.choice(g, size=(B,len(g))) for g in groups.values()], axis=1)


def samples(rows, idx):
    def vals(k):
        return np.array([r[k] for r in rows],dtype=float)[idx]
    out = {k: vals(k).mean(axis=1) for k in ('rf','root','exact')}
    with np.errstate(invalid='ignore', divide='ignore'):
        for e in EVENTS:
            tp, fp, fn = (vals(e+'_'+k).sum(axis=1) for k in ('tp','fp','fn'))
            out[e+'_f1'] = 2*tp/(2*tp+fp+fn)
        out['T2_fpr'] = vals('T2_false_call').sum(axis=1)/vals('T2_negative').sum(axis=1)
    for k in ('wall','cpu','rss'):
        out[k] = np.median(vals(k), axis=1)
    return out


def interval(v):
    valid = v[np.isfinite(v)]
    if len(valid):
        return [float(x) for x in np.quantile(valid,[.025,.975])]
    return [None, None]


def contrasts(by_key, mode, family_ids):
    arms = [((t, a), (t, b)) for t in TYPES for a, b in (
        ('aioi_DL','GeneRax_DL'), ('aioi_DTL','GeneRax_DTL'), ('aioi_DTLX','GeneRax_DTL'),
        ('aioi_DTLX','aioi_DTL'))]
    arms += [((b,m), (a,m)) for m in METHODS for a,b in combinations(TYPES,2)]
    result = []
    for left,right in arms:
        pairs = [(by_key[f,*left,mode], by_key[f,*right,mode]) for f in family_ids]
        good = [(a,b) for a,b in pairs if a['status'] == b['status'] == 'success']
        if not good:
            continue
        ar, br = zip(*good)
        idx = resample(ar, np.random.default_rng(73615))
        sa, sb = samples(ar,idx), samples(br,idx)
        a, b = aggregate(ar), aggregate(br)
        for k in METRICS:
            if a[k] is None or b[k] is None:
                continue
            v = sa[k] - sb[k]
            low, high = interval(v)
            result.append(dict(mode=mode, left='/'.join(left), right='/'.join(right), metric=k,
                               n=len(ar), left_value=a[k], right_value=b[k], difference=a[k]-b[k],
                               ci_low=low, ci_high=high, valid_bootstrap_draws=int(np.isfinite(v).sum())))
    return result


def main():
    source_check()
    cases = {c['family']:c for c in records(OUT/'inputs.jsonl.gz')}
    raw = records(OUT/'results.jsonl.gz') + records(OUT/'extension.jsonl.gz')
    data = [score(cases[r['family']],r) for r in raw]
    by_key = {rowkey(r):r for r in data}
    assert len(by_key) == len(data) == 4320
    assert set(by_key) == set(product(cases,TYPES,METHODS,MODES))
    data.sort(key=rowkey)
    dumpcsv(OUT/'family_metrics.csv.gz',data)
    output = []; paired = []; cohorts = {}; status = []
    for mode in MODES:
        for subset in (['full'] if mode == 'controlled' else ['full','original24']):
            families = sorted(f for f,c in cases.items() if subset=='full' or c['rep']<2)
            common = [f for f in families if all(by_key[f,t,m,mode]['status']=='success'
                                                  for t,m in product(TYPES,METHODS))]
            cohorts[mode+'_'+subset] = common
            for t,m in product(TYPES,METHODS):
                group = [by_key[f,t,m,mode] for f in families]
                statuses = Counter(r['status'] for r in group)
                assert not (set(statuses) - set(STATUS))
                info = dict(mode=mode,subset=subset,type=t,method=m,planned=len(group))
                if subset == 'full':
                    status.append(dict(**info,**{s:statuses[s] for s in STATUS},
                                       median_wall_all=float(np.median([r['wall'] for r in group]))))
                for scope, rr in [('common18',[by_key[f,t,m,mode] for f in common]),
                                  ('arm_success',[r for r in group if r['status']=='success'])]:
                    output.append(dict(**info,scope=scope,**aggregate(rr)))
        paired.extend(contrasts(by_key,mode,sorted(cases)))
    dumpcsv(OUT/'summary.csv', output)
    dumpcsv(OUT/'completion.csv', status)
    dumpcsv(OUT/'paired_contrasts.csv', paired)
    waves = []
    for name,keep in [('original24',lambda r:r['rep']<2),('additional96',lambda r:r['rep']>=2)]:
        for t,m in product(TYPES,METHODS):
            rr=[r for r in data if r['mode']=='ml' and r['type']==t and r['method']==m and keep(r)]
            ok=[r for r in rr if r['status']=='success']
            waves.append(dict(wave=name,type=t,method=m,planned=len(rr),complete=len(ok),
                              median_wall_all=float(np.median([r['wall'] for r in rr])),
                              median_cpu_per_wall_complete=float(np.median([r['cpu']/r['wall'] for r in ok])) if ok else None))
    dumpcsv(OUT/'fitted_waves.csv',waves)
    (OUT/'cohorts.json').write_text(json.dumps(cohorts,indent=2)+'\n')
    truth = {e:sum(len(c['truth'][e]) for c in cases.values()) for e in EVENTS}
    truth['T2_positive_families'] = sum(bool(c['truth']['T2']) for c in cases.values())
    truth['T2_negative_families'] = len(cases) - truth['T2_positive_families']
    truth['initial_root_accuracy'] = float(np.mean([summary(parse(c['true_tree']))[3] == summary(parse(c['initial']))[3] for c in cases.values()]))
    baseline = []
    for c in cases.values():
        a, b = summary(parse(c['true_tree'])), summary(parse(c['initial']))
        baseline.append(len(a[2] ^ b[2]) / (2 * len(a[2])))
    truth['initial_normalized_rf'] = float(np.mean(baseline))
    truth['common_sets'] = {}
    for group, families in cohorts.items():
        cc = [cases[f] for f in families]
        truth['common_sets'][group] = dict(families=len(cc),
            events={e:sum(len(c['truth'][e]) for c in cc) for e in EVENTS},
            transfer_positive_families=sum(bool(c['truth']['T2']) for c in cc),
            strata={'/'.join(k):v for k,v in sorted(Counter((c['generator'],c['regime']) for c in cc).items())})
    (OUT/'truth_counts.json').write_text(json.dumps(truth,indent=2)+'\n')


if __name__ == '__main__':
    main()
