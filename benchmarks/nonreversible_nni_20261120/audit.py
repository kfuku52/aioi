"""Check output inventory, source identities, and paired tree-level diagnostics."""
from collections import Counter
import gzip
import hashlib
import json
from generate_panel import CONDS, HERE, OUT
from confirm import parse, summary, sha
from normalize_calls import family_rows


def main():
    manifest=json.loads((OUT/'run.json').read_text())
    for p in [HERE/'design.md', HERE/'probe.cpp', HERE/'run.py', HERE/'generate_panel.py',
              OUT/'inputs.jsonl.gz', OUT/'families.jsonl.gz']:
        assert sha(p)==manifest['sha256'][p.name]
    def records(name):
        with gzip.open(OUT/name,'rt') as f:
            return {r['family']:r for r in map(json.loads,f)}
    inp=records('inputs.jsonl.gz'); rows={r['family']:r for r in family_rows()}
    assert rows.keys()==inp.keys() and len(rows)==432
    check=json.loads((OUT/'summary.json').read_text())
    stats={}
    for cond in [*CONDS,'all']:
        group=[r for f,r in rows.items() if cond=='all' or inp[f]['condition']==cond]
        assert len(group)==(432 if cond=='all' else 108)
        completed=[r for r in group if r['status']=='success']
        cells=Counter((r['generator'],r['regime'],r['condition']) for r in group)
        assert set(cells.values())=={9}
        headroom=sum(r['A']['rf']>0 for r in completed)
        truth=sum(r['n_truth_t'] for r in completed)
        for r in completed:
            a,b,rctl,c=[r[k] for k in 'ABRC']
            base=summary(parse(a['tree']))
            assert base[2]==summary(parse(b['tree']))[2]
            assert c['objective']>=b['objective']-1e-7
            assert len(inp[r['family']]['truth_T2'])==r['n_truth_t']
            for s in [a,b,rctl,c]:
                assert s['T2'][0]+s['T2'][2]==r['n_truth_t']
            for s in [c,rctl]:
                assert s['moves']<=s['sweeps']<=2
                assert s['evaluations']>=s['impossible']
        stats[cond]=dict(complete=len(completed), baseline_imperfect_RF=headroom, truth_T2=truth,
             opted_second_C_move=sum(r['C']['moves']==2 for r in completed),
             C_impossible=sum(r['C']['impossible'] for r in completed),
             R_impossible=sum(r['R']['impossible'] for r in completed),
             C_families_impossible=sum(r['C']['impossible']>0 for r in completed),
             C_improved_joint=sum(r['C']['objective']>r['B']['objective']+1e-8 for r in completed))
        assert check[cond]['n']==len(completed)
    inventories={p.name:sha(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='audit.json'}
    (OUT/'audit.json').write_text(json.dumps(dict(panel=stats,sha256=inventories),indent=2)+'\n')


if __name__=='__main__':
    main()
