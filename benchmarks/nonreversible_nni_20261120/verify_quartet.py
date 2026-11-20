"""Exhaustively reconstruct the two-sweep quartet search via public CLI scores."""
import argparse
import json
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory
from generate_panel import OUT
from confirm import parse, summary

RESOLUTIONS = [('ab','cd'), ('ac','bd'), ('ad','bc')]
PENDANT = dict(a=.11,b=.08,c=.12,d=.09)


def tree(resolution, length):
    def pair(side):
        return '('+','.join(f'{g}:{PENDANT[g]}' for g in side)+f'):{length/2:.17g}'
    return '('+','.join(pair(side) for side in RESOLUTIONS[resolution])+');'


def verify(folder,binary,probe):
    rng=random.Random(7382)
    sequence=''.join(rng.choices('ACGT',k=256))
    other=''.join(rng.choices('ACGT',k=256))
    fasta=''
    for gene,anc in zip('abcd',[sequence,other,sequence,other]):
        s=''.join(rng.choice('ACGT') if rng.random()<.04 else c for c in anc)
        fasta+=f'>{gene}\n{s}\n'
    (folder/'aln').write_text(fasta)
    (folder/'map').write_text('gene\tspecies\n'+''.join(f'{g}\ts{g}\n' for g in 'abcd'))
    (folder/'species').write_text('((sa:1,sb:1):1,(sc:1,sd:1):1);')
    (folder/'start').write_text(tree(0,.2))
    answer={}
    for condition,rates in [('finite',(.2,.2,.2)),('restricted',(0,0,.2))]:
        (folder/'rates').write_text(json.dumps(dict(zip(('duplication','transfer','loss'),rates))))
        cache={}
        for arm in ['C','R']:
            def objective(resolution,length):
                if condition=='restricted' and resolution:
                    # All four species present, no duplication, transfer or X.
                    return float('-inf')
                k=resolution,length
                if k not in cache:
                    (folder/'candidate').write_text(tree(*k))
                    cmd=[binary,'evaluate','--gene-tree',folder/'candidate','--species-tree',folder/'species',
                         '--alignment',folder/'aln','--mapping',folder/'map','--model','JC','--datatype','dna',
                         '--reconciliation','DTLX','--parameter-mode','fixed','--x-rate','fixed:0',
                         '--dtl-parameters',folder/'rates','--root-evidence','joint','--root-support','conditional']
                    doc=json.loads(subprocess.check_output(cmd,text=True))
                    roots=[r for r in doc['root_support']['roots'] if r['log_reconciliation'] is not None]
                    assert len(doc['root_support']['roots'])==5
                    cache[k]={a:max(r['log_reconciliation']+(r['log_sequence_circulation'] if a=='C'
                                        else doc['scores']['log_sequence']) for r in roots) for a in ['C','R']}
                return cache[k][arm]
            current,length,moves=0,.2,0
            for _ in range(2):
                score,top,d=max(((objective(top,d),top,d) for top in [current]+[i for i in range(3) if i!=current]
                               for d in (length,length*.5,length*2)),key=lambda x:x[0])
                if top==current: break
                current,length=top,d
                moves+=1
            args=[probe, folder/'start',folder/'aln',folder/'species',folder/'map',
                  *map(str,rates),'0','uniform','1',arm]
            numbers,returned=subprocess.check_output(args,text=True).splitlines()
            start,obj,seq,rec,nmoves,nsweep,neighbors,evals,impossible=map(float,numbers.split())
            error=abs(obj-score)
            assert error<1e-7 and int(nmoves)==moves and moves==int(condition=='finite')
            assert summary(parse(returned))[2]==summary(parse(tree(top,d)))[2]
            if condition=='restricted': assert impossible>0
            answer[condition+'/'+arm]=dict(error=error,moves=moves,impossible_trials=int(impossible),
                                          correct_resolution=top,evaluations=int(evals))
    return answer


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('binary',type=Path);p.add_argument('probe',type=Path)
    a=p.parse_args()
    with TemporaryDirectory() as tmp: out=verify(Path(tmp),a.binary,a.probe)
    (OUT/'quartet.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out)
