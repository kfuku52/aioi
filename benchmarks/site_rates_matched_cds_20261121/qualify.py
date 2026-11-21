"""Test fixed mixture transport on an independent all-state fixture."""
import json
import subprocess
import tempfile
from pathlib import Path
from common import (PRIOR_OUT,OUT,BASE,SUFFIX,SETTINGS,TYPES,source_check,as_dict,fair,multi,matrix_file,
                    WORK_RATES,WORK_WEIGHTS,COMPOSITION,KAPPA,OMEGA,fixed_suffix,native_fixed)


def check(engines):
    data=json.loads((PRIOR_OUT/'capability.json').read_text())['input']
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for name,s in data.items():(d/name).write_text(s)
        (d/'map').write_text('gene\tspecies\n'+''.join(g+'\t'+s+'\n' for g,s in (line.split() for line in data['links'].splitlines())))
        matrix_file(d/'Q')
        for dt in TYPES:
            seq=d/('aa.fa' if dt=='aa' else 'direct.fa')
            base=BASE[dt]
            for setting in SETTINGS:
                p=.2 if 'I' in setting else 0.
                model=dict(gamma_shape=.7,invariant_fraction=p,category_rates=([0.] if p else [])+[r/(1-p) for r in WORK_RATES],
                           category_weights=([p] if p else [])+[w*(1-p) for w in WORK_WEIGHTS])
                label=dt+'-'+setting
                gene=(multi(d/'Q') if dt=='codon' else base)+fixed_suffix(model,setting)
                cfg=dict(paths=dict(alignment=str(d/'multi.fa' if dt=='codon' else seq),initial=str(d/'nj')),model=gene)
                (d/'families').write_text(fair.families_text(cfg,d/'links'))
                g=subprocess.run([engines['GeneRax']['path'],'--species-tree',d/'st','--families',d/'families','--geneSearchStrategy','EVAL','--rec-model','UndatedDTL','--dtl-rates-opt','NONE','--prefix',d/label],capture_output=True,text=True,cwd=d,env=fair.ENV)
                if g.returncode:raise RuntimeError(label+' '+g.stdout[-500:]+g.stderr[-500:])
                directory=d/label/'results/family'
                gl=float((directory/'stats.txt').read_text().split()[0])
                args=[engines['aioi']['path'],'evaluate','--species-tree',d/'st','--mapping',d/'map','--alignment',seq,'--gene-tree',directory/'geneTree.newick',
                      '--datatype',dt,'--model',base+SUFFIX[setting],'--parameter-mode','fixed','--reconciliation','none','--root-support','off',*native_fixed(model,setting)]
                if dt=='codon':args+=['--omega',str(OMEGA),'--kappa',str(KAPPA),'--codon-frequencies',','.join(map(str,COMPOSITION))]
                q=subprocess.run(args,cwd=d,capture_output=True,text=True,env=fair.ENV)
                if q.returncode:raise RuntimeError(label+' '+q.stderr[-500:])
                al=json.loads(q.stdout)['scores']['log_sequence']
                results.append(dict(type=dt,setting=setting,aioi=al,generax=gl,difference=al-gl,passed=abs(al-gl)<.01))
    assert all(r['passed'] for r in results)
    return results

def main():
    results=check(source_check()['engines'])
    (OUT/'qualification.json').write_text(json.dumps(results,indent=2)+'\n')
    print([(r['type'],r['setting'],round(r['difference'],4)) for r in results])

if __name__=='__main__':main()
