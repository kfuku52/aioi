#!/usr/bin/env python3
"""Publish the completed RAM adoption gate while common delivery is pending."""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/ram-20261025-main-0.1.8'
LEGACY=ROOT/'benchmarks/results/ram-20261025'
DOC=ROOT/'docs/ram_20261025'
def read(path):return json.loads(path.read_text())
def dump(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def main():
    selection=read(OUT/'selection-ready.json')
    assert selection['status']=='confirmed' and selection['adopted_proposals']==[4,6,9,11]
    measurements=read(OUT/'paired-v2/summary.json')
    assert len(measurements)==18
    assert all(row['exact_stdout_pairs']==5 for row in measurements)
    samples=read(OUT/'paired-v2/samples.json')
    assert len(samples)==216 and all(row['status']=='success' for row in samples)
    pairs={}
    for row in samples:pairs.setdefault((row['cell'],row['repetition']),[]).append(row['stdout_sha256'])
    assert len(pairs)==108 and all(len(values)==2 and len(set(values))==1 for values in pairs.values())
    before=read(OUT/'paired-v2/protocol.json')
    native=int(re.search(r'0 tests failed out of (\d+)',(OUT/'build-2.log').read_text())[1])
    evidence=dict(stage='RAM adoption confirmed; common integrated delivery pending',
        base='3d825c9b5753b2a47c93d69879f5966c7b5d1ee8',candidate_version='0.1.8-dev',
        selection=selection,native_tests_passed=native,
        source_manifest=read(OUT/'candidate-v2-source-manifest.json'),
        before_build=read(OUT/'before-build.json'),candidate_build=read(OUT/'build.json'),
        first_series=dict(protocol=read(LEGACY/'paired-v1/protocol.json'),summary=read(LEGACY/'paired-v1/summary.json')),
        confirmation=dict(protocol=before,summary=measurements,samples=samples),
        limitations=['These are setup/kernel process peaks, not full-inference memory limits.',
            'Gradient reclamation affects the explicitly selected analytic optimizer.',
            'Timing is descriptive; external host activity is uncontrolled.',
            'Final merged-source native/reference/sanitizer/install/five-method verification is pending.'])
    dump(DOC/'evidence.json',evidence)
    dump(DOC/'measurements-v1.json',evidence['first_series'])
    dump(DOC/'measurements-v2.json',evidence['confirmation'])
    report=DOC/'report.md';text=report.read_text().replace('Shortlisted:', 'Selected locally:').replace('Shortlisted after deeper review:', 'Selected locally after deeper review:')
    marker='<!-- BEGIN FINAL MEASUREMENTS -->'
    if marker in text:text=text[:text.index(marker)].rstrip()+'\n'
    lines=[marker,'## RAM adoption confirmation','',
        f'Native tests pass ({native}/{native}). All18 registered cells completed with one warmup and five alternating measured pairs each. '
        'All216 attempts succeeded; all108 scientific output pairs, including warmups, matched exactly. '
        'The CPU gate rejects a median regression above10% where baseline user time is at least0.2s; '
        'shorter cells remain timer-limited. Four changes passed together, so overlapping savings are not added as independent gains.','',
        '| Workload | Before peak MiB | After peak MiB | RAM change | Before user s | After user s |',
        '|---|---:|---:|---:|---:|---:|']
    for row in measurements:
        m,t=row['peak_rss_bytes'],row['user_seconds']
        label=' / '.join(map(str,row['cell']))
        lines.append(f"| {label} | {m['baseline']/2**20:.3f} | {m['candidate']/2**20:.3f} | {m['relative_change']*100:+.1f}% | {t['baseline']:.4f} | {t['candidate']:.4f} |")
    lines+=['','These measurements compare the recorded3d825c9 baseline and the RAM-only candidate. '
        'They do not substitute for final integrated-source verification. The four locally selected changes are ready to combine '
        'with the separately reviewed speed and accuracy work; native, mathematical references, full ASan/UBSan, installed contracts '
        'and the standing five-method suite must then run on that actual final source/binary.','',
        '[All evidence](evidence.json) · [Initial rejected-candidate measurements](measurements-v1.json) · [Confirmation samples](measurements-v2.json)']
    report.write_text(text.rstrip()+'\n\n'+'\n'.join(lines)+'\n')
    for name in ('implementation_status.md','five_method_comparison.md'):
        path=ROOT/'docs'/name;old=path.read_text();begin='<!-- BEGIN RAM 20261025 -->';end='<!-- END RAM 20261025 -->'
        if begin in old:old=old[:old.index(begin)]+old[old.index(end)+len(end):].lstrip('\n')
        title,rest=old.split('\n',1)
        section=(begin+'\n## RAM adoption gate (2026-10-25)\n\n'
            f'Twelve individual reviews selected four RAM changes. Native {native}/{native};18 cells,90 measured pairs '
            '(108 including warmups),216 successful attempts, exact scientific outputs and the registered RAM/CPU gates pass. '
            'This is a setup/kernel comparison against3d825c9, not a new full-inference or maximum-scale claim. '
            'Common merged-source verification and its actual-binary five-method comparison are pending; historical panels below remain unchanged. '
            'RQ-09/M6 remains partial.\n\n[Report](ram_20261025/report.md) · [Evidence](ram_20261025/evidence.json)\n'+end+'\n')
        path.write_text(title+'\n\n'+section+'\n'+rest.lstrip('\n'))
    print(json.dumps(dict(stage=evidence['stage'],native=native,sha256=hashlib.sha256((DOC/'evidence.json').read_bytes()).hexdigest())))
if __name__=='__main__':main()
