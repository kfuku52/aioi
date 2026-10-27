"""Boundary, legacy-invariance and independent proposal-stream checks."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import fair_compare as f
from event_accuracy import native_events,key

def verify(before,after,output):
    rows=[];sample_selected=0
    with tempfile.TemporaryDirectory(prefix='aioi-sampled-contract-') as tmp:
        w=Path(tmp);(w/'s').write_text('((A:1,B:1):1,C:2):1;\n');(w/'g').write_text('((a:.1,c:.1):.1,(b:.1,d:.1):.1);\n')
        (w/'m').write_text('gene\tspecies\na\tA\nb\tB\nc\tC\nd\tA\n');(w/'a').write_text('>a\nAACCGGTTAACC\n>b\nAACCAGTTAACC\n>c\nTTGGCCAATTGG\n>d\nTTGGCCACTTGG\n')
        common=['evaluate','--species-tree',str(w/'s'),'--gene-tree',str(w/'g'),'--mapping',str(w/'m'),'--alignment',str(w/'a'),'--datatype','dna','--model','JC','--reconciliation','DTLX','--parameter-mode','fixed','--dtl-parameters',str(w/'r'),'--traceback-mode','viterbi_derivation','--root-support','off']
        def run(binary,extra,code=0):
            p=subprocess.run([str(binary),*common,*extra],capture_output=True,text=True,timeout=120)
            if p.returncode!=code:raise ValueError((extra,p.returncode,p.stderr))
            return json.loads(p.stdout) if code==0 else None
        for rates in [(0.12,.04,.2),(.3,.2,.5),(.15,0.,.3)]:
            f.dump(w/'r',dict(zip(('duplication','transfer','loss'),rates)))
            for rho in (.2,1.):
                for eta in (0.,.3,1.):
                    for cond in ('none','at-least-one'):
                        if rates[0]==0 and eta==0:continue # incompatible repeated-species quartet
                        args=['--x-rate',f'fixed:{eta}','--default-detection',str(rho),'--ascertainment',cond]
                        a=run(before,args);b=run(after,args)
                        for name in ('scores','model','search','reconciliation_state','outputs'):
                            if a[name]!=b[name]:raise ValueError('Opt-out state changed: '+name)
                        oldargs=args+['--event-inference','conditional','--event-draws','128','--event-seed','19']
                        a=run(before,oldargs)['event_inference'];b=run(after,oldargs)['event_inference']
                        for name in ('root_entropy','roots','rates','eta','root_likelihood_evaluations'):
                            if a[name]!=b[name]:raise ValueError('Legacy decoder state changed: '+name)
                        sampled=oldargs+['--event-decoder','sampled','--event-candidates','64','--event-x-beta','2']
                        p=run(after,sampled)['event_inference'];sample_selected+=p['selected_candidate']>=p['candidate_viterbi_histories']
                        q=run(after,oldargs+['--event-decoder','sampled','--event-candidates','1','--event-x-beta','4'])['event_inference']
                        for name in ('supports','empty_event_draws'):
                            def strip(x):return [{k:v for k,v in t.items() if k!='selected'} for t in x] if isinstance(x,list) else x
                            # Candidate-only features with zero support can be
                            # added for serialization; positive MC draws must match.
                            x,y=p[name],q[name]
                            if isinstance(x,list):x=[t for t in x if t['count']];y=[t for t in y if t['count']]
                            if strip(x)!=strip(y):raise ValueError('Proposal controls changed utility draws')
                        pred=native_events(p['reconciliation_document'])
                        for kind in ('D','T2','X'):
                            if {key(x['feature'][1:]) for x in p['supports'] if x['selected'] and x['feature'][0]==kind}!=set(pred[kind]):raise ValueError('Sampled document features differ')
                        rows.append(dict(rates=rates,rho=rho,eta=eta,ascertainment=cond,selected_source=p['candidate_utilities'][p['selected_candidate']]['source']))
        if not sample_selected:raise ValueError('No test selected a posterior-sample candidate')
        for control in (['--event-decoder','sampled'],['--event-inference','conditional','--event-candidates','2'],['--event-inference','conditional','--event-x-beta','2']):run(after,['--x-rate','fixed:.3',*control],3)
        for control in (['--event-candidates','0'],['--event-candidates','4097'],['--event-x-beta','.9'],['--event-x-beta','4.1']):run(after,['--x-rate','fixed:.3','--event-inference','conditional','--event-decoder','sampled',*control],2)
    f.dump(output,dict(status='passed',cases=len(rows),posterior_sample_selected=sample_selected,rows=rows,before=f.engine(before),after=f.engine(after)))
    print(dict(status='passed',cases=len(rows),posterior_sample_selected=sample_selected))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--output',type=Path,required=True);o=p.parse_args();verify(o.before.resolve(),o.aioi.resolve(),o.output)
