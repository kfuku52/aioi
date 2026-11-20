from common import *
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from trees import parse,summary
import sys

def main():
    protocol=read(OUT/'protocol.json')
    scores={(r['family'],r['method']):r for r in lines(OUT/'family-scores.jsonl.gz')}
    cases={c['family']:c for c in lines(OUT/'inputs.jsonl.gz')}
    tasks=[]
    for i in range(15):
        for r in lines(OUT/f'fits-{i:02}.jsonl.gz'):
            f,m=r['family'],r['method']
            if not m.startswith('aioi') or r['status']!='success': continue
            if m=='aioi_DTLX' or f.endswith('-000'):
                tasks.append((cases[f],r,scores[f,m]))
    def check(t):
        c,raw,score=t; m=raw['method'];st=raw['raw']['reconciliation_state']
        with TemporaryDirectory() as td:
            root=Path(td)
            (root/'s').write_text(st['species_tree']);(root/'g').write_text(st['gene_tree'])
            (root/'a').write_text(c['fasta']);(root/'m').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(st['mapping'].items())))
            (root/'r').write_text(json.dumps({k:st[k] for k in ('duplication','transfer','loss')}))
            cmd=[protocol['engines']['aioi']['path'],'evaluate','--species-tree',str(root/'s'),'--gene-tree',str(root/'g'),
                 '--mapping',str(root/'m'),'--alignment',str(root/'a'),'--datatype','dna','--model','JC',
                 '--reconciliation',m.split('_')[1],'--parameter-mode','fixed','--dtl-parameters',str(root/'r'),
                 '--origin',st['origin'],'--ascertainment','at-least-one' if st['ascertainment'] else 'none','--root-support','conditional']
            if 'X' in m: cmd+=['--x-rate','fixed:'+str(st['eta'])]
            measure(cmd,root/'out',root/'err');d=read(root/'out')
            assert d['status']=='success' and abs(d['scores']['log_reconciliation']-st['log_reconciliation'])<1e-7
            true_weights={summary(parse(x['gene_tree_newick']))[3]:x['weight'] for x in d['root_support']['roots']}
            mine={tuple(x['side']):x['weight'] for x in score['root_weights']}
            assert set(true_weights)==set(mine)
            error=max(abs(mine[k]-p) for k,p in true_weights.items())
            assert error<1e-8,error
            if m=='aioi_DTLX':
                assert d['outputs']['observable_loss_support']['calls']==score['fixed_calls']
            return m,error
    with ThreadPoolExecutor(8) as pool:result=list(pool.map(check,tasks))
    spec=ROOT/'aioi_codex_spec_v0.3.0';inv=read(spec/'manifest_sha256.json')['files']
    assert all(sha(spec/k)==v for k,v in inv.items())
    write(OUT/'checks.json',dict(native_root_weight_checks=dict(Counter(m for m,e in result)),max_weight_difference=max(e for m,e in result),
        all_replayed_native_DTLX_fixed_calls=sum(m=='aioi_DTLX' for m,e in result),original_spec_files=len(inv),
        source_sha256={p.name:sha(p) for p in HERE.iterdir() if p.is_file()},data_sha256={p.name:sha(p) for p in OUT.glob('*.jsonl.gz')},
        binary_sha256=protocol['engines']['aioi']['executable_sha256']))
    print('native weight and fixed support checks:',len(result),flush=True)
if __name__=='__main__':main()
