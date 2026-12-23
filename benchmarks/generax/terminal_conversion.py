"""Paired controls for terminal tract evidence and split-eta NNI.

Use a new directory for each run. The simulator, topology comparison and
evaluation driver are development tools. No code here is used by the CLI.
"""
import argparse
import concurrent.futures
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import tempfile

import trees
from x1_scope_calibration import generator, rotate


SUITE = Path(__file__).with_name("terminal_conversion_20261223.json")


def evolve(sequence, distance, rng):
    # JC transition as a mixture of retaining and resampling the base.
    keep = math.exp(-4*distance/3)
    return ''.join(x if rng.random() < keep else rng.choice('ACGT') for x in sequence)


def simulate(text, columns, rng):
    nodes, root = trees.parse(text)
    seq = {}

    def visit(i, a):
        node = nodes[i]
        if not node['children']:
            seq[node['label']] = a
        for child in node['children']:
            visit(child, evolve(a, nodes[child]['length'], rng))
    visit(root, ''.join(rng.choices("ACGT", k=columns)))
    return seq


def evaluate(exe, gene, seq, mapping, rates, flags):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p/'g').write_text(gene+'\n')
        (p/'s').write_text('(A,B);\n')
        (p/'m').write_text('gene\tspecies\n'+''.join(f'{i}\t{s}\n' for i,s in mapping.items()))
        (p/'a').write_text(''.join(f'>{i}\n{v}\n' for i,v in seq.items()))
        (p/'r').write_text(json.dumps(dict(zip(['duplication','transfer','loss'], rates))))
        cmd = [exe]+('evaluate --species-tree s --gene-tree g --alignment a --mapping m '
                     '--model JC --datatype dna --reconciliation DTLX --parameter-mode fixed '
                     '--x-rate fixed:0.5 --dtl-parameters r --root-support off --support-draws 0').split()
        return json.loads(subprocess.check_output(cmd+flags, cwd=p, timeout=60))


def conversion(exe, cfg, seed, rep):
    n = cfg["columns"]
    seq = simulate(cfg["tree"], n, random.Random(seed+'/seq'))
    rng = random.Random(seed+'/plant')
    names = 'abcdefgh'
    mapping = {x:'A' if x in 'abcd' else 'B' for x in names}
    possible = [(x,y) for x in names for y in names if x != y and mapping[x] == mapping[y]]
    donor, recipient = rng.choice(possible)
    partial_start = rng.randrange(n-max(length for length in cfg["lengths"] if length<n)+1)
    converted = evolve(seq[donor], cfg["distance"], rng)
    flags = ['--conversion-profile','on','--conversion-mean-length',str(cfg['mean_length']),
             '--conversion-distance',str(cfg['distance'])]
    for length in cfg["lengths"]:
        a = dict(seq)
        start = 0 if length==n else partial_start
        end = start+length
        a[recipient] = seq[recipient][:start]+converted[start:end]+seq[recipient][end:]
        mask = random.Random(seed+'/mask')
        a = {k:''.join('-' if mask.random()<cfg["gap_probability"] else b for b in v)
             for k,v in a.items()}
        out = evaluate(exe, cfg['tree'], a, mapping, (.1,0,0), flags)['conversion_profile']
        assert out['status']=='ok' and out['ordered_pairs']==len(possible)
        c = out["candidate"]
        pair = (c["donor"],c["recipient"]) if c else None
        iou = 0.
        if length and pair == (donor,recipient):
            left, right = c['start']-1, c['end']
            iou = max(0,min(right,end)-max(left,start))/(max(right,end)-min(left,start))
        yield dict(rep=rep,length=length,log_ratio=out["log_likelihood_ratio"],
                   log_tract_over_whole=out["log_tract_over_whole"],
                   log_whole_over_no_c=out["log_whole_over_no_c"],
                   sister=int(names.index(donor)//2 == names.index(recipient)//2),
                   direction=int(length>0 and pair==(donor,recipient)),
                   reversed=int(length>0 and pair==(recipient,donor)),iou=iou,
                   pair_weight=c["pair_weight"] if c else None)


def nni(exe,cfg,seed,rep,draw,stratum,n):
    if stratum == 'terminal':
        # Condition the ancestor on immediate speciation. All subsequent
        # duplications occur in terminal species branches.
        def relabel(t):
            return 'B' if isinstance(t,str) else (relabel(t[0]),relabel(t[1]))
        latent = (draw(random.Random(seed+'/A'),n,0),relabel(draw(random.Random(seed+'/B'),n,0)))
    else:
        assert stratum == 'unrestricted'
        latent = draw(random.Random(seed+'/latent'),n,n)
    for within,mixed in cfg['cases']:
        mapping = {}
        def label(t):
            if isinstance(t,str):
                k = 'g'+str(len(mapping))
                mapping[k] = t
                return k
            return label(t[0]),label(t[1])

        def newick(t):
            if isinstance(t,str):
                return t
            length = cfg['branch_length']
            return f'({newick(t[0])}:{length},{newick(t[1])}:{length})'

        def paths(t, path=()):
            if isinstance(t,tuple):
                if path:
                    yield path
                for i in range(2):
                    yield from paths(t[i],path+(i,))

        def perturb(t, path, side):
            u,v = t[path[0]],t[1-path[0]]
            if len(path)==1:
                return (u[side],v),u[1-side]
            return perturb(u,path[1:],side),v

        true = label(rotate(latent, random.Random(seed+'/rotate'), within, mixed))
        t = newick(true)+';'
        seq = simulate(t,cfg['columns'],random.Random(seed+'/jc'))
        rng = random.Random(seed+'/edit')
        start = newick(perturb(true,rng.choice(list(paths(true))),rng.randrange(2)))+';'
        # A further NNI on an X1 draw may be impossible at zero T and L.
        # Keep every input by using positive T/L in both scoring arms.
        result = evaluate(exe,start,seq,mapping,(cfg['duplication'],.01,.03),
                          ['--x-scope-profile','nni'])
        sweep = result['x1_scope_nni']
        assert sweep['neighbors']==2*(2*n-2)
        truth = trees.summary(trees.parse(t))

        def rf(gene):
            est = trees.summary(trees.parse(gene))
            assert est[0]==truth[0]
            return len(truth[1]^est[1]),len(truth[2]^est[2])
        assert rf(start)[0]==2
        row = dict(rep=rep,within=within,mixed=mixed,stratum=stratum,n=n,
                   profile_gain=result['x1_scope_profile']['gain_over_shared'],
                   changed=sweep['shared']['newick']!=sweep['split']['newick'])
        for kind in ('shared','split'):
            state = sweep[kind]
            assert state['gain']>=0
            row[kind+'_rooted'],row[kind+'_unrooted'] = rf(state['newick'])
            row[kind+'_gain'] = state['gain']
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--aioi',required=True,type=Path)
    parser.add_argument('--directory',required=True,type=Path)
    parser.add_argument('--workers',default=1,type=int)
    args = parser.parse_args()
    args.directory.mkdir()
    suite = json.loads(SUITE.read_bytes())
    exe = args.aioi.resolve()
    draw = generator(suite['nni']['duplication'])
    print('executable',hashlib.sha256(exe.read_bytes()).hexdigest(),flush=True)
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        for kind in ('conversion','nni'):
            def run(rep):
                seed = f"{suite['seed']}/{kind}/{rep}"
                params = exe,suite[kind],seed,rep
                if kind=='conversion':
                    return list(conversion(*params))
                return [r for stratum,n in suite[kind]['strata']
                        for r in nni(*params,draw,stratum,n)]
            with (args.directory/(kind+'.csv')).open('x',newline='') as f:
                for i,rows in enumerate(pool.map(run,range(suite['replicates']))):
                    if not i:
                        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
                        writer.writeheader()
                    writer.writerows(rows)
            print(kind,suite['replicates']*len(rows),flush=True)


if __name__=='__main__':
    main()
