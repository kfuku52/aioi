#!/usr/bin/env python3
"""Render already-verified evidence; no inference, measurement or re-audit."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/ram-20261025-main-0.1.8'
DOC=ROOT/'docs/ram_20261025'
LEGACY=ROOT/'benchmarks/results/ram-20261025'
def read(p):return json.loads(p.read_text())
def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    delivery,audit,selection=(read(OUT/p) for p in ('delivery.json','audit.json','selection-ready.json'))
    assert delivery['status']==audit['status']=='pass' and selection['adopted_proposals']==[4,6,9,11]
    rows=read(OUT/'five/results.json');summary=read(OUT/'five/summary.json');protocol=read(OUT/'five/protocol.json')
    measurements=read(OUT/'paired-v2/summary.json')
    columns=('dataset','family','method','repetition','status','reused','key','wall_seconds',
             'process_peak_rss_bytes','counted_evaluations','metrics')
    evidence=dict(base='3d825c9b5753b2a47c93d69879f5966c7b5d1ee8',version='0.1.8-dev',
        selection=selection,delivery=delivery,audit=audit,raw_root=str(OUT),
        source_manifest=read(OUT/'candidate-v2-source-manifest.json'),
        source_manifest_sha256=sha(OUT/'candidate-v2-source-manifest.json'),
        before_build=read(OUT/'before-build.json'),candidate_build=read(OUT/'build.json'),
        first_series=dict(protocol=read(LEGACY/'paired-v1/protocol.json'),summary=read(LEGACY/'paired-v1/summary.json')),
        confirmation=dict(protocol=read(OUT/'paired-v2/protocol.json'),summary=measurements,
                          samples=read(OUT/'paired-v2/samples.json')),
        cli_pairs=dict(protocol=read(OUT/'cli-pairs/protocol.json'),samples=read(OUT/'cli-pairs/samples.json'),
                       verification=read(OUT/'cli-pairs/verification.json')),
        five=dict(protocol=protocol,summary=summary,statuses=dict(Counter(r['status'] for r in rows)),
                  rows=[{k:r.get(k) for k in columns} for r in rows]),
        limitations=['External host activity uncontrolled; wall time descriptive.',
                     'Kernel/setup RSS is not full-inference peak RSS or a total memory limit.',
                     'Gradient reclamation affects the opt-in analytic optimizer.',
                     '10000-tip compression is not1000-species/10000-sequence full ML completion.',
                     'macOS ASan/UBSan only; leak detection disabled; hosted Linux results separate.'])
    dump(DOC/'evidence.json',evidence)
    dump(DOC/'measurements-v1.json',evidence['first_series'])
    dump(DOC/'measurements-v2.json',evidence['confirmation'])
    tests={name:int(re.search(r'0 tests failed out of (\d+)',(OUT/(name+'.log')).read_text())[1])
           for name in ('native-tests','reference-tests','sanitize-tests')}
    table=['| Method | Success / scheduled | Partial / timeout / failed / missing / other | Common RF | Mean wall s | Mean peak MiB |',
           '|---|---:|---|---:|---:|---:|']
    for method in summary['methods']:
        s=method['statuses'];other=method['runs']-sum(s.get(k,0) for k in ('success','partial','timeout','failed','missing'))
        table.append(f"| {method['method']} | {s.get('success',0)} / {method['runs']} | "+
            ' / '.join(str(s.get(k,0)) for k in ('partial','timeout','failed','missing'))+f" / {other} | "+
            ' | '.join('—' if v is None else f'{v:.6f}' for v in
                (method['unrooted_rf_normalized'],method['wall_seconds'],
                 method['process_peak_rss_bytes']/2**20 if method['process_peak_rss_bytes'] is not None else None))+' |')
    header=('## RAM reductions, 0.1.8-dev (2026-10-25)\n\n'
        'Four measured changes were adopted after twelve separate subagent reviews: index-only pattern keys, '
        'ordered recipient views with bounded small rows, dense-buffer ownership transfer, and gradient last-use reclamation. '
        'The outgoing-message candidate was rejected for its measured runtime regression.\n\n'
        f"Release native {tests['native-tests']}/{tests['native-tests']}, mathematical-reference build {tests['reference-tests']}/{tests['reference-tests']}, "
        f"Debug ASan/UBSan {tests['sanitize-tests']}/{tests['sanitize-tests']}, installed version/output contracts and independent audits pass. "
        'Leak detection is disabled on this Mac. RQ-09/M6 remains partial; full maximum-scale ML, '
        'total-memory enforcement, compiler-free deployment and other platforms are not established by this study.\n\n'
        f"Standing scope: {summary['datasets']} inputs/{summary['families']} families, {len(rows)} planned rows, "
        f"{summary['common_pairs']} common output pairs/{summary['complete_pairs']} all-success pairs. "
        f"Reused rows {sum(r['reused'] for r in rows)}; all recorded statuses remain in the denominator. "
        'Single worker,60s wall ceiling,500000 native counted-evaluation ceiling, one repetition, seed0. '
        'Shared ceilings are not equal consumed time or evaluation work. Timings are descriptive; no accuracy superiority is claimed.\n\n')
    links='[Twelve-proposal report](ram_20261025/report.md) · [Full evidence](ram_20261025/evidence.json)\n'
    section='<!-- BEGIN RAM 20261025 -->\n'+header+'\n'.join(table)+'\n\n'+links+'<!-- END RAM 20261025 -->\n'
    for name in ('implementation_status.md','five_method_comparison.md'):
        path=ROOT/'docs'/name;old=path.read_text();begin='<!-- BEGIN RAM 20261025 -->';end='<!-- END RAM 20261025 -->'
        if begin in old:old=old[:old.index(begin)]+old[old.index(end)+len(end):].lstrip('\n')
        title,rest=old.split('\n',1);path.write_text(title+'\n\n'+section+'\n'+rest.lstrip('\n'))
    report=DOC/'report.md';text=report.read_text().replace('Shortlisted:', 'Adopted:').replace('Shortlisted after deeper review:', 'Adopted after deeper review:')
    marker='<!-- BEGIN FINAL MEASUREMENTS -->'
    if marker in text:text=text[:text.index(marker)].rstrip()+'\n'
    lines=[marker,'## Final confirmation','',
        'Five measured alternating pairs and one warmup pair per cell; all18 cells retained. '
        'Every attempt succeeded and every paired scientific checksum matched. '
        'Values below are medians; setup repetition counts are included in the workload. '
        'Times include process startup. Kernel/setup reductions do not imply the same reduction in a complete inference.','',
        '| Workload | Before peak MiB | After peak MiB | RAM change | Before wall s | After wall s |',
        '|---|---:|---:|---:|---:|---:|']
    for r in measurements:
        m,t=r['peak_rss_bytes'],r['wall_seconds'];label=' / '.join(map(str,r['cell']))
        lines.append(f"| {label} | {m['baseline']/2**20:.3f} | {m['candidate']/2**20:.3f} | {m['relative_change']*100:+.1f}% | {t['baseline']:.4f} | {t['candidate']:.4f} |")
    lines+=['','## Verification','',header.split('\n\n')[1],
        f"Independent checks: `{json.dumps(audit['checks'],sort_keys=True)}`. Maximum absolute errors: `{json.dumps(audit['maximum_absolute_error'])}`.",
        f"End-to-end native pairs: {evidence['cli_pairs']['verification']['exact_complete_pairs']} complete exact pairs including warmups, "
        'covering ordinary DL/DTL/DTLX and an explicit analytic-DTLX control. Model, scores, stopping/evaluation counts, tree bytes and trace events match; trace software versions differ as intended.','',
        'The original21-file specification bundle and its manifest are unchanged. No Python/Rust/nwkit product dependency, '
        'model fallback, schema change, tag, release, new remote or unrelated primary-checkout change is included.','',
        'Reproduce in a fresh checkout of the published source: run `prepare.py`, then '
        '`benchmarks/ram_20261025/serial.py` around `build_baseline.py` and `confirm_and_deliver.py`, '
        'then run `readout.py`. The baseline source is an immutable '
        'archive of the recorded commit. Scripts name the original shared development tools/dependencies explicitly. '
        'Use `/opt/benchmark/user/miniforge3-arm64/bin/python` (Python3.14.7) for these development-only drivers. '
        'Use fresh output directories; retained historical attempts must not be overwritten.','',
        '[Complete machine-readable evidence](evidence.json) · [Initial rejected-candidate measurements](measurements-v1.json) · '
        '[All confirmation samples](measurements-v2.json)']
    report.write_text(text.rstrip()+'\n\n'+'\n'.join(lines)+'\n')
    print(json.dumps(dict(tests=tests,scheduled=len(rows),statuses=dict(Counter(r['status'] for r in rows)),
                         adopted=selection['adopted_proposals'],evidence_sha256=sha(DOC/'evidence.json'))))
if __name__=='__main__':main()
