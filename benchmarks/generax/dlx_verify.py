"""Legacy scientific invariance and DLX saved-state independent likelihood."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import fair_compare as f
from event_counts import CountInside,shape


def main():
    p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--output',type=Path,required=True);o=p.parse_args()
    pairs=0;new=0
    with tempfile.TemporaryDirectory(prefix='dlx-verify-') as tmp:
        work=Path(tmp)
        (work/'s').write_text('((A:1,B:1):1,C:2):1;\n')
        (work/'g').write_text('((a:0.1,c:0.1):0.1,(b:0.1,d:0.1):0.1);\n')
        (work/'a').write_text('>a\nAACCGGTTAACC\n>b\nAACCAGTTAACC\n>c\nTTGGCCAATTGG\n>d\nTTGGCCACTTGG\n')
        (work/'m').write_text('gene\tspecies\na\tA\nb\tB\nc\tC\nd\tA\n')
        for t in (0.,.04):f.dump(work/('r'+str(t)),dict(duplication=.12,transfer=t,loss=.2))
        inputs=['--species-tree',str(work/'s'),'--gene-tree',str(work/'g'),'--alignment',str(work/'a'),'--mapping',str(work/'m'),'--datatype','dna','--root-support','off']
        for action in ('evaluate','infer'):
            for model in ('none','DL','DTL','DTLX'):
                for parameter_mode in ('fixed','ml'):
                    for subst in ('JC','JC+G4'):
                        args=[action,*inputs,'--model',subst,'--reconciliation',model,'--parameter-mode',parameter_mode]
                        if model!='none':args+=['--dtl-parameters',str(work/('r0.0' if model=='DL' else 'r0.04'))]
                        if model=='DTLX':args+=['--x-rate','fixed:0.3' if parameter_mode=='fixed' else 'auto']
                        if action=='infer':args+=['--max-evaluations','20000','--max-rounds','3','--root-search','all']
                        result=[]
                        for binary in (o.before,o.aioi):
                            r=subprocess.run([str(binary.resolve()),*args],capture_output=True,text=True,timeout=60)
                            if r.returncode not in (0,6):raise RuntimeError(r.stderr)
                            result.append(json.loads(r.stdout))
                        if result[0]['scores']!=result[1]['scores'] or result[0]['search']!=result[1]['search'] or result[0]['model']!=result[1]['model']:
                            raise ValueError('Legacy model scientific state changed: '+str(args))
                        pairs+=1
        for parameter_mode in ('fixed','ml'):
            for eta in ('fixed:0','fixed:.3','auto'):
                if parameter_mode=='fixed' and eta=='auto':continue
                args=['infer',*inputs,'--model','JC','--reconciliation','DLX','--parameter-mode',parameter_mode,'--x-rate',eta,
                      '--dtl-parameters',str(work/'r0.0'),'--max-evaluations','30000','--max-rounds','3','--root-search','all','--traceback-mode','viterbi_derivation']
                r=subprocess.run([str(o.aioi.resolve()),*args],capture_output=True,text=True,timeout=60)
                if r.returncode not in (0,6):raise RuntimeError(r.stderr)
                run=json.loads(r.stdout);state=run['reconciliation_state'];assert state['transfer']==0 and state['model']=='DLX'
                kernel=CountInside(state['species_tree'],state['mapping'],{k:state[k] for k in ('duplication','transfer','loss')},state['detection'],state['origin'])
                score=kernel.evaluate(shape(state['gene_tree']),state['eta'])
                if abs(score['log_likelihood']-state['log_reconciliation'])>1e-8:raise ValueError('Independent DLX score differs')
                new+=1
    f.dump(o.output,dict(status='passed',legacy_exact_pairs=pairs,DLX_independent_checks=new,before=f.engine(o.before),after=f.engine(o.aioi)))
    print(json.dumps(dict(legacy_exact_pairs=pairs,DLX_independent_checks=new)))


if __name__=='__main__':main()
