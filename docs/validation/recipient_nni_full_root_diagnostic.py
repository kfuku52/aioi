"""Separate 180s baseline replay; never replace the primary 60s timeout rows."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
from recipient_nni_study import read, dump, frozen
from recipient_nni_returns import command
from final_aggregation_agreement import agreement, numeric_agreement
from fair_compare import execute

primary = ROOT / 'benchmarks/results/recipient-nni-heldout'
follow = ROOT / 'benchmarks/results/recipient-nni-followup'
frozen(follow)
case = next(row for row in read(primary / 'return-cases.json') if row['id'] == 'root-full-0')
new = next(row for row in read(primary / 'return-results.json')
           if row['case'] == case['id'] and row['method'] == 'fast')
folder = follow / 'diagnostics/full-root-baseline-180s'
result = execute(command(case, 'baseline', folder), folder, time.perf_counter() + 180)
result.update(case=case['id'], method='baseline', diagnostic_only=True,
              deadline_seconds=180, replaces_primary_timeout=False)
if result['exit_code'] in [0, 6]:
    old_record = read(folder / 'aioi.run.json')
    new_record = read(Path(new['folder']) / 'aioi.run.json')
    count = old_record['search']['evaluations'] + 1 + \
        (old_record['parameter_diagnostics'] or {}).get('diagnostic_evaluations', 0)
    assert count == new['total_counted'] == 1999
    assert old_record['search']['root_candidates'] == 1997
    score_delta = agreement(old_record, new_record)
    traces = [[json.loads(line) for line in (path / 'aioi.search.jsonl').read_text().splitlines()]
              for path in [folder, Path(new['folder'])]]
    trace_delta = numeric_agreement(*traces)
    assert (folder / 'aioi.gene_tree.nwk').read_bytes() == \
        (Path(new['folder']) / 'aioi.gene_tree.nwk').read_bytes()
    result.update(total_counted=count, root_candidates=1997,
                  maximum_score_difference=score_delta, maximum_trace_difference=trace_delta,
                  same_scientific_state=True, same_tree_bytes=True)
dump(folder / 'result.json', result)
dump(follow / 'full-root-diagnostic.json', result)
frozen(follow)
print(json.dumps({key: value for key, value in result.items()
                  if key not in ['command']}), flush=True)
