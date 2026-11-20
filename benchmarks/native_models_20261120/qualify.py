"""IQ-TREE protein cross-check and normal-search codon smoke through the public CLI."""
import argparse
import gzip
import json
from pathlib import Path
import re
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'unrest_root_20261120'))
from compare import invoke, midpoint_roots, clade_lengths, summary, parse
from panel import ROOT,sha


def main():
    p=argparse.ArgumentParser()
    p.add_argument('native',type=Path)
    p.add_argument('iq',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    ex=ROOT/'examples'
    report={'native_sha256':sha(args.native),'iqtree_sha256':sha(args.iq)}
    common=['--species-tree',ex/'species.nwk','--mapping',ex/'gene_to_species.tsv']
    tree=ex/'initial_gene.nwk'
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        cmd=[args.native,'evaluate',*common,'--gene-tree',tree,'--alignment',ex/'family.aa.fasta',
             '--datatype','aa','--model','LG','--parameter-mode','fixed','--reconciliation','DTL',
             '--dtl-parameters',ex/'reconciliation/native-x1/rates.json','--root-evidence','joint','--root-model','nq.pfam']
        invoke(cmd,d)
        results=json.loads((d/'out').read_text())['root_support']['roots']
        midpoints=midpoint_roots(tree.read_text())
        errors=[]
        for result in results:
            key=summary(parse(result['gene_tree_newick']))[3]
            (d/'midpoint').write_text(midpoints[key])
            invoke([args.iq,'-s',ex/'family.aa.fasta','-te',d/'midpoint','-m','NQ.PFAM',
                    '-blfix','-blmin','1e-12','-root','-keep-ident','-nt','1','-pre',d/'iq','-redo'],d)
            chk=gzip.decompress((d/'iq.ckp.gz').read_bytes()).decode()
            iq_ll=float(re.search(r'CandidateSet:\s+0: ([-.\deE+]+)',chk)[1])
            iq_tree=clade_lengths((d/'iq.treefile').read_text())
            sent=clade_lengths(midpoints[key])
            assert sent.keys()==iq_tree.keys() and max(abs(sent[k]-iq_tree[k]) for k in sent)<1e-9
            errors.append(result['log_sequence_nq_pfam']-iq_ll)
        report['protein_iqtree']={'rootwise_native_minus_iq':errors,'n':len(errors)}
        assert max(map(abs,errors))<1e-4
        report['directional_infer']={}
        for dt,base,rootmodel,field in [('dna','JC','unrest','log_sequence_unrest'),
                                        ('aa','LG','nq.pfam','log_sequence_nq_pfam')]:
            settings=[*common,'--alignment',ex/f'family.{dt}.fasta','--datatype',dt,'--model',base,
                      '--reconciliation','DTLX','--parameter-mode','fixed','--x-rate','fixed:.2',
                      '--dtl-parameters',ex/'reconciliation/native-x1/rates.json','--root-evidence','joint',
                      '--root-model',rootmodel,'--support-draws','0']
            invoke([args.native,'infer','--gene-tree',tree,*settings],d)
            doc=json.loads((d/'out').read_text())
            assert doc['status']=='success'
            (d/'inferred').write_text(doc['outputs']['gene_tree_newick'])
            invoke([args.native,'evaluate','--gene-tree',d/'inferred',*settings],d)
            evaluated=json.loads((d/'out').read_text())
            def scores(record):
                return {summary(parse(r['gene_tree_newick']))[3]:r[field] for r in record['root_support']['roots']}
            original,replayed=scores(doc),scores(evaluated)
            assert original.keys()==replayed.keys()
            err=max(abs(original[k]-replayed[k]) for k in original)
            assert err<1e-7,(rootmodel,err)
            report['directional_infer'][rootmodel]=dict(status=doc['status'],roots=len(original),replay_error=err)
        jobs=[]
        for model in ['GY94+F3X4','MG94+F1X4']:
            cmd=[args.native,'infer',*common,'--gene-tree',tree,'--alignment',ex/'family.codon.fasta',
                 '--datatype','codon','--model',model,'--reconciliation','none','--parameter-mode','ml',
                 '--max-rounds','30','--max-evaluations','100000']
            cost=invoke(cmd,d)
            doc=json.loads((d/'out').read_text())
            assert doc['status']=='success' and doc['model']['omega']!=1
            m=doc['model']
            outfile=d/'returned';outfile.write_text(doc['outputs']['gene_tree_newick'])
            replay=[args.native,'evaluate',*common,'--gene-tree',outfile,'--alignment',ex/'family.codon.fasta',
                    '--datatype','codon','--model',model,'--reconciliation','none','--parameter-mode','fixed',
                    '--omega',str(m['omega']),'--kappa',str(m['kappa']),
                    '--codon-frequencies',','.join(map(str,m['codon_composition']))]
            invoke(replay,d)
            r=json.loads((d/'out').read_text())
            delta=r['scores']['log_sequence']-doc['scores']['log_sequence']
            assert abs(delta)<1e-7,delta
            jobs.append(dict(model=model,status=doc['status'],kappa=m['kappa'],omega=m['omega'],
                             fixed_replay_difference=delta,cost=cost))
        report['codon_ml_search']=jobs
        report['codon_reconciliation']={}
        for rec in ['DL','DLX','DTL','DTLX']:
            rates=d/'dtl'
            rates.write_text(json.dumps(dict(duplication=.1,transfer=.05 if 'T' in rec else 0.,loss=.15)))
            cmd=[args.native,'infer',*common,'--gene-tree',tree,'--alignment',ex/'family.codon.fasta',
                 '--datatype','codon','--model','GY94+F3X4','--parameter-mode','fixed','--reconciliation',rec,
                 '--dtl-parameters',rates,'--max-evaluations','100000','--max-rounds','30','--traceback-mode','viterbi_derivation']
            if 'X' in rec:cmd+=['--x-rate','fixed:.2']
            invoke(cmd,d)
            doc=json.loads((d/'out').read_text())
            assert doc['status']=='success' and doc['scores']['feasible']
            report['codon_reconciliation'][rec]=doc['scores']['log_reconciliation']
    args.output.write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    main()
