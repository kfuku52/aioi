"""Final evidence identities and immutable source/output checks, after timing."""
import argparse
import csv
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import fair_compare as f
from event_stability_study import BASE,METHODS

def verify(base):
    native=f.read(base/'native-source-freeze.json');pipeline=f.read(base/'pipeline-source-freeze.json')
    # Audit the actual compiled snapshot, retaining unrelated concurrent edits.
    for name,h in native['files'].items():
        if f.sha(base/'source-after'/name)!=h:raise ValueError('Compiled source archive changed: '+name)
    revision=f.read(f.ROOT/'docs/validation/event-stability-20261027/presentation-revision.json')
    for name,h in pipeline['files'].items():
        if f.sha(base/'pipeline-source'/name)!=h:raise ValueError('Frozen pipeline archive changed: '+name)
        expected=revision['after_sha256'] if name==revision['source'] else h
        if f.sha(name)!=expected:raise ValueError('Pipeline/presentation source changed: '+name)
    original=f.read(f.ROOT/'aioi_codex_spec_v0.3.0/manifest_sha256.json')['files']
    for name,h in original.items():
        if f.sha(f.ROOT/'aioi_codex_spec_v0.3.0'/name)!=h:raise ValueError('Original bundle changed: '+name)
    summary=f.read(base/'confirmation/summary.json');rows=f.read(base/'confirmation/execution/parsed.json');protocol=f.read(base/'confirmation/execution/protocol.json')
    if len(rows)!=1152 or summary['audit']['warmup_rows']!=384 or summary['audit']['nondeterministic_successes']:raise ValueError('Measurement matrix differs')
    if f.sha(base/'selection.json')!=pipeline['selection_sha256']:raise ValueError('Prospective selection changed')
    inventory_checks=0
    for row in f.read(base/'confirmation/execution/results.json'):
        if row['inventory']!=f.inventory(Path(row['measurement']['folder'])) or f.digest(row['key'])!=row['key_sha256']:raise ValueError('Receipt changed')
        inventory_checks+=1
    metrics=list(csv.DictReader((f.ROOT/'docs/validation/event-stability-20261027/metrics.csv').open()))
    if len(metrics)!=576:raise ValueError('CSV matrix differs')
    identities=0
    for panel,part in summary['panels'].items():
        for method,table in part['methods'].items():
            for kind,e in table['events'].items():
                c=e['counts'];tp,fp,fn=c['TP'],c['FP'],c['FN']
                expected=dict(F1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,recall=tp/(tp+fn) if tp+fn else None,precision=tp/(tp+fp) if tp+fp else None,FDR=fp/(tp+fp) if tp+fp else None,event_accuracy=tp/(tp+fp+fn) if tp+fp+fn else None)
                for name,value in expected.items():
                    actual=e[name]['value']
                    if actual!=value and (actual is None or value is None or abs(actual-value)>1e-12):raise ValueError('Metric identity differs')
                    identities+=1
    # Check the exported numerator/denominator against the same metric value.
    ratio_exports=0
    for item in metrics:
        if not item['event']:continue
        num,den=float(item['numerator']),float(item['denominator'])
        value=float(item['value']) if item['value'] else None
        if den and (value is None or abs(value-num/den)>1e-12):raise ValueError('Exported ratio differs')
        if not den and value is not None:raise ValueError('Undefined denominator represented as a value')
        ratio_exports+=1
    first={}
    for row in sorted(rows,key=lambda row:row['repetition']):
        if row['status']=='success' and row['method'] in ('aioi_DTLX_before','aioi_DTLX_after'):first.setdefault((row['dataset'],row['method']),row)
    primary_pairs=0
    for dataset in sorted({d for d,m in first}):
        before,after=[f.read(first[dataset,m]['run_path']) for m in ('aioi_DTLX_before','aioi_DTLX_after')]
        for name in ('scores','model','reconciliation_state'):
            if before[name]!=after[name]:raise ValueError('Companion changed matched primary state: '+name)
        primary_pairs+=1
    report=f.ROOT/'docs/dtlx_event_stability_20261027.md';links=0
    for link in re.findall(r'\]\(([^)]+)\)',report.read_text()):
        if '://' in link or link.startswith('#'):continue
        if not (report.parent/link).resolve().exists():raise ValueError('Missing report artifact: '+link)
        links+=1
    artifacts={}
    for name in ('overview','selectivity'):
        for ext in ('png','svg'):
            path=f.ROOT/f'docs/figures/event-stability-20261027-{name}.{ext}'
            if ext=='svg':ET.parse(path)
            artifacts[str(path.relative_to(f.ROOT))]=f.sha(path)
    for path in (report,f.ROOT/'docs/validation/event-stability-20261027/metrics.csv',base/'selection.json',base/'confirmation/summary.json'):
        artifacts[str(path.relative_to(f.ROOT))]=f.sha(path)
    evidence=dict(native_source_tree=str(base/'source-after'),working_tree_drift_receipt=f.sha(f.ROOT/'docs/validation/event-stability-20261027/source-drift.json'),presentation_revision=revision,status='passed',native_source_files=len(native['files']),pipeline_source_files=len(pipeline['files']),original_bundle_files=len(original),
                  calibration_rows=528,confirmation_rows=len(rows),warmup_rows=384,inventory_checks=inventory_checks,
                  measured_statuses=summary['audit']['statuses'],warmup_statuses=summary['audit']['warmup_statuses'],metric_identities=identities,exported_ratio_checks=ratio_exports,matched_primary_pairs=primary_pairs,csv_rows=len(metrics),report_local_links=links,svg_parse=2,artifacts=artifacts,
                  decoder_audit=f.read(base/'confirmation/decoder-audit.json'),standing=f.read(f.ROOT/'docs/validation/event-stability-20261027/five-verification.json'))
    f.dump(f.ROOT/'docs/validation/event-stability-20261027/closeout.json',evidence);print({k:v for k,v in evidence.items() if k not in ('artifacts','decoder_audit','standing')})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,default=BASE);o=p.parse_args();verify(o.directory.resolve())
