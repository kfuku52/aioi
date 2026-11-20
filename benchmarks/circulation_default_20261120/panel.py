"""Generate independent histories; apply the frozen pilot's sequence simulator."""
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'docs/validation/circulation-default-20261120'
sys.path[:0]=[str(HERE.parent/'nonreversible_roots_20261120'),str(HERE.parent/'manuscript_confirmation_20261119')]
from inputs import simulate
from prepare import standard
from trees import nj_start
CONDS=('reversible','circulation','off_axis','gc_shift')

def make(item):
    g,r,i=item
    design=json.loads((HERE.parent/'generax/rf_power_design_20261027.json').read_text())
    design['seeds']['master']=1620000000
    src=standard(design,g,r,i)
    cond=CONDS[i%4]
    c=simulate(src,'circulation' if cond=='off_axis' else cond,1 if (i//4)%2 else -1)
    if cond=='off_axis':
        # Relabel nucleotide states only. Rebuild NJ from the observed alignment.
        lines=c['fasta'].splitlines()
        seq={name[1:]:s.translate(str.maketrans('GT','TG')) for name,s in zip(lines[::2],lines[1::2])}
        c['fasta']=''.join(f'>{gene}\n{s}\n' for gene,s in seq.items())
        c['initial']=nj_start(seq,src['seed']+371101)
    c.update(condition=cond,family='circ037-'+c['family'],history_seed=src['seed'])
    return c

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        cases=list(pool.map(make,[(g,r,i) for g in range(2) for r in range(6) for i in range(36)]))
    with gzip.open(ROOT/'docs/validation/native-event-support-20261120/inputs.jsonl.gz','rt') as f:
        old=[json.loads(line) for line in f]
    assert len({c['history_seed'] for c in cases})==len({c['species'] for c in cases})==432
    assert not {c['history_seed'] for c in cases}.intersection(c['seed'] for c in old)
    assert not {c['species'] for c in cases}.intersection(c['species'] for c in old)
    with gzip.open(OUT/'inputs.jsonl.gz','xt') as out:
        for c in cases:out.write(json.dumps(c,separators=(',',':'))+'\n')
