"""Independent per-site, per-category rooted likelihood at every midpoint."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[name]='1'
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import jsonschema
import numpy as np
from scipy.special import logsumexp
from verify_native_models import ROOT,EX,DNA,AA,CODONS,CODE,generator,pruned,midpoints,parse,summary,fasta

def components(dt,q,pi,cycles):
    if dt=='aa':
        raw=(ROOT/'include/aioi/detail/nq_pfam.hpp').read_text().split('nq_pfam{')[1].split('};')[0]
        return [generator(np.fromstring(raw.rstrip().rstrip(','),sep=',').reshape(20,20))]
    if dt=='dna':
        orders=[[[0,1,2,3]],[[0,1,3,2]],[[0,2,1,3]]][:cycles]
    else:
        boxes={}
        for i,c in enumerate(CODONS):boxes.setdefault((c[:2],CODE[c]),[]).append(i)
        orders=[[v for v in boxes.values() if len(v)==4]]
        assert len(orders[0])==8
    models=[]
    for groups in orders:
        for amplitude in (0.,-.4,.4,-.8,.8):
            flow=q*pi[:,None]
            for box in groups:
                edges=list(zip(box,box[1:]+box[:1]))
                delta=amplitude*min(flow[i,j] for i,j in edges)
                for i,j in edges:flow[i,j]+=delta;flow[j,i]-=delta
            modified=flow/pi[:,None]
            np.testing.assert_allclose(modified.sum(1),0,atol=3e-14)
            np.testing.assert_allclose(pi@modified,0,atol=2e-15)
            assert np.min(modified[~np.eye(len(pi),dtype=bool)])>=0
            np.testing.assert_allclose(-pi@modified.diagonal(),1,atol=3e-14)
            if dt=='codon':
                for i,j in zip(*np.nonzero(modified!=q)):
                    if abs(modified[i,j]-q[i,j])>1e-13:
                        assert CODONS[i][:2]==CODONS[j][:2] and CODE[CODONS[i]]==CODE[CODONS[j]]
            models.append((modified,pi))
    return models

def check(binary,d):
    tree=(EX/'initial_gene.nwk').read_text().replace('D1:0.15','D1:1.7').replace('B1:0.10','B1:0')
    (d/'tree').write_text(tree);edges=midpoints(tree)
    schema=json.loads((ROOT/'schemas/run.schema.json').read_text())
    maxima={}
    for dt,base,root,alphabet in [('dna','GTR','circulation',DNA),('aa','LG','nq.pfam',AA),
                                  ('codon','GY94+F61','synonymous-cycle',CODONS),('codon','MG94+F3X4','synonymous-cycle',CODONS)]:
        seq=fasta(EX/f'family.{dt}.fasta')
        prefix={'dna':'RN','aa':'BZ','codon':'GCN---'}[dt]
        seq['A1']=prefix+seq['A1'][len(prefix):]
        (d/'fa').write_text(''.join(f'>{k}\n{v}\n' for k,v in seq.items()))
        common=[str(binary),'evaluate','--alignment',str(d/'fa'),'--species-tree',str(EX/'species.nwk'),
                '--gene-tree',str(d/'tree'),'--mapping',str(EX/'gene_to_species.tsv'),'--datatype',dt,
                '--reconciliation','DTLX','--dtl-parameters',str(EX/'reconciliation/native-x1/rates.json'),
                '--parameter-mode','fixed','--x-rate','fixed:.2','--event-support','dtx']
        if dt=='dna':common+=['--frequencies','.1,.2,.3,.4','--exchangeabilities','1,2,3,4,5,6']
        for modifier in ['+R4','+R4+I','+G2+I','+I','']:
            if not modifier and dt!='codon':continue
            args=common+['--model',base+modifier,'--root-model',root,'--root-evidence','joint']
            if modifier.startswith('+R4'):args+=['--free-rate-rates','0,.3,1.4,2.6','--free-rate-weights','.09,.21,.39,.31']
            doc=json.loads(subprocess.check_output(args))
            jsonschema.validate(doc,schema)
            if modifier=='+R4':
                infer=[args[0],'infer',*args[2:],'--topology-moves','nni','--max-evaluations','500000']
                inferred=json.loads(subprocess.check_output(infer))
                jsonschema.validate(inferred,schema)
                baseline=infer.copy()
                start=baseline.index('--root-model')
                del baseline[start:start+4]
                ordinary=json.loads(subprocess.check_output(baseline))
                assert inferred['scores']==ordinary['scores']
                assert inferred['reconciliation_state']==ordinary['reconciliation_state']
                assert not inferred['terminal_nni']['applied']
                assert len(inferred['root_support']['roots'])==len(edges)
                assert all('log_sequence_'+root.replace('.','_').replace('-','_') in r
                           for r in inferred['root_support']['roots'])
                assert all(not any(k.startswith('log_sequence_') for k in r)
                           for r in ordinary['root_support']['roots'])
            model=doc['model'];pi=np.array(model['frequencies']);q=np.array(doc['substitution_Q']).reshape(len(pi),len(pi))
            models=components(dt,q,pi,3)
            roots=doc['root_support']['roots']
            assert len(roots)==len(edges)
            errors=[]
            for entry in roots:
                mid=edges[summary(parse(entry['gene_tree_newick']))[3]]
                ll=[pruned(matrix,freq,seq,alphabet,mid,model['category_rates'],model['category_weights']) for matrix,freq in models]
                score=entry['log_sequence_'+root.replace('.','_').replace('-','_')]
                errors.append(abs(score-(logsumexp(ll)-np.log(len(ll)))))
            assert max(errors)<1e-7,(dt,modifier,errors)
            maxima[base+modifier]=max(errors)
        if dt=='dna':
            args=common+['--model','GTR+R4','--free-rate-rates','1,1,1,1','--free-rate-weights','.11,.22,.33,.34','--root-evidence','joint']
            for cycles in ['1','3']:
                def read(cmd):return [r['log_sequence_circulation'] for r in json.loads(subprocess.check_output(cmd))['root_support']['roots']]
                np.testing.assert_allclose(read(args+['--root-cycles',cycles]),read(common+['--model','GTR','--root-evidence','joint','--root-cycles',cycles]),rtol=0,atol=1e-8)
            assert subprocess.run(args+['--root-model','unrest'],capture_output=True).returncode==3
        if dt!='codon':assert subprocess.run(common+['--model',base,'--root-model','synonymous-cycle'],capture_output=True).returncode==3
    print(json.dumps(maxima,indent=2))

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:check(Path(sys.argv[1]).resolve(),Path(tmp))
