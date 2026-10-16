#!/usr/bin/env python3
"""A2-A4 native CLI invariance and independent Decimal80 wire replay, development only."""
import argparse
from collections import Counter
from decimal import Decimal, localcontext
import hashlib
import json
from math import comb
from pathlib import Path
import subprocess
import jsonschema

D=Decimal

def replay(doc):
    rec=doc['reconciliations'][0];c=rec['model']['conditions'];trees={t['id']:t for t in doc['trees']};s={n['id']:n for n in trees['S']['nodes']};h={n['id']:n for n in trees['H']['nodes']};n=len(s)
    parents={child:key for key,node in s.items() for child in node['children']}
    def ancestor(a,b):
        while True:
            if a==b:return True
            if b not in parents:return False
            b=parents[b]
    recipients={a:[b for b in s if not ancestor(a,b) and not ancestor(b,a)] for a in s}
    with localcontext() as context:
        context.prec=80
        pd,pt,ps,pl={},{},{},{}
        for a in s:
            t=D(str(c['transfer'])) if recipients[a] else D(0);d=D(str(c['duplication']));l=D(str(c['loss']));den=1+d+t+l
            ps[a],pd[a],pt[a],pl[a]=1/den,d/den,t/den,l/den
        empty={a:D(0) for a in s}
        for _ in range(100000):
            updated={a:pl[a]+pd[a]*empty[a]**2+pt[a]*empty[a]*(sum(empty[b] for b in recipients[a])/len(recipients[a]) if recipients[a] else 0)+ps[a]*(empty[node['children'][0]]*empty[node['children'][1]] if node['children'] else 1-D(str(c['detection'][node['label']]))) for a,node in s.items()}
            error=max(abs(updated[a]-empty[a]) for a in s);empty=updated
            if error<D('1e-70'):break
        else:raise AssertionError('Decimal extinction did not converge')
        q={a:D(1)/n if c['origin']=='uniform' else D(a==trees['S']['root']) for a in s}
        count={}
        def copies(a):
            if a in count:return count[a]
            node=h[a];out=Counter()
            if not node['children']:out[c['mapping'][node['label']]]=1
            else:
                for b in node['children']:out.update(copies(b))
            count[a]=out;return out
        copies(trees['H']['root']);weight=q[rec['events'][0]['upper_node']];terminals=0
        for event in rec['events'][1:]:
            a=event['upper_node'];ann=event['annotations'];arity=ann['observed_arity'];kind=event['type']
            if kind=='leaf':factor=ps[a]*D(str(c['detection'][s[a]['label']]))
            elif kind=='duplication':factor=pd[a]
            elif kind=='speciation':factor=ps[a]*(empty[ann['marginalized_species']] if arity==1 else 1)
            else:
                assert event['recipient_node'] in recipients[a]
                factor=pt[a]/len(recipients[a])*(empty[a] if arity==1 else 1)
            if arity==2:
                x,y=[count[key] for key in ann['ordered_gene_children']]
                for species in x.keys()|y.keys():factor/=comb(x[species]+y[species],x[species])
            if arity!=1:terminals+=1
            weight*=factor
        assert terminals==len(h)
        eta=D(str(c['eta']));blocks={b['source_nodes'][0]:b for t in doc['transformations'] for b in t['blocks']};consumed={b['source_nodes'][1] for b in blocks.values()}
        for a,node in h.items():
            if not node['children'] or a in consumed:continue
            eligible=sum(bool(h[b]['children']) for b in node['children'])
            if a in blocks:weight*=eta/(2*eligible)
            elif eligible:weight*=1-eta
        z=sum(q[a]*(1-empty[a]) for a in s)
        return float(weight.ln()-(z.ln() if c['ascertainment']=='at-least-one' else 0))

def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.directory.exists() or a.output.exists():p.error('Preserve old evidence; choose new paths')
    folder=a.directory.resolve();folder.mkdir(parents=True);root=Path(__file__).resolve().parents[1]
    fixtures={'S.nwk':'((A,B),C);\n','G.nwk':'((a:0.1,c:0.3):0.1,(b:0.2,d:0.4):0.2);\n','A.fasta':'>a\nAAAACCCC\n>b\nAAAACCCT\n>c\nTTTTGGGG\n>d\nTTTTGGGA\n','M.tsv':'gene\tspecies\na\tA\nb\tB\nc\tC\nd\tA\n','Q.tsv':'species\tdetection_prob\nA\t0.73\nB\t0.87\nC\t0.44\n'}
    for name,text in fixtures.items():(folder/name).write_text(text)
    inputs=['--species-tree',str(folder/'S.nwk'),'--gene-tree',str(folder/'G.nwk'),'--alignment',str(folder/'A.fasta'),'--mapping',str(folder/'M.tsv'),'--species-quality',str(folder/'Q.tsv'),'--datatype','dna','--model','JC+G4','--root-support','off'];fields=['scores','model','search','parameter_diagnostics','seed_diagnostics','dtlx_initialization','solver'];pairs=[];max_error=0
    for command in ('evaluate','infer'):
      for mode in ('fixed','ml'):
       for model in ('DL','DTL','DTLX'):
        rates=folder/(model+'.rates.json');rates.write_text(json.dumps({'duplication':.1,'transfer':0 if model=='DL' else .03,'loss':.2}))
        for origin in ('uniform','crown'):
         for ascertainment in ('none','at-least-one'):
          tag='-'.join((command,mode,model,origin,ascertainment));options=[command,*inputs,'--reconciliation',model,'--parameter-mode',mode,'--dtl-parameters',str(rates),'--origin',origin,'--ascertainment',ascertainment]
          if model=='DTLX':options+=['--x-rate','fixed:0.35']
          if command=='infer':options+=['--max-evaluations','5000','--max-rounds','3'];options+=['--sequence-seed','off'] if mode=='ml' else []
          def run(binary,suffix,extra=()):
            completed=subprocess.run([str(binary.resolve()),*options,*extra],text=True,capture_output=True);(folder/(tag+'.'+suffix+'.json')).write_text(completed.stdout);(folder/(tag+'.'+suffix+'.stderr')).write_text(completed.stderr);assert completed.returncode in (0,6),(tag,completed.stderr);return completed.returncode,json.loads(completed.stdout)
          old_code,old=run(a.baseline,'old');new_code,new=run(a.aioi,'new');trace_code,traced=run(a.aioi,'trace',['--traceback-mode','viterbi_derivation'])
          assert old_code==new_code==trace_code
          assert all(old[f]==new[f]==traced[f] for f in fields),tag
          assert all(new['outputs'][key]==value for key,value in old['outputs'].items()) and new['outputs']['reconciliation_document'] is None
          doc=traced['outputs']['reconciliation_document'];jsonschema.validate(doc,json.loads((root/'schemas/reconciliation_document.schema.json').read_text()));jsonschema.validate(traced['reconciliation_state'],json.loads((root/'schemas/fixed_reconciliation_state.schema.json').read_text()))
          weight=replay(doc);difference=abs(weight-doc['reconciliations'][0]['summary']['log_weight']);assert difference<1e-10*max(1,abs(weight)),(tag,difference);max_error=max(max_error,difference)
          prefix=folder/(tag+'.restored');result=subprocess.run([str(a.aioi.resolve()),'reconcile','--run',str(folder/(tag+'.trace.json')),'--prefix',str(prefix)],text=True,capture_output=True);assert result.returncode==0,(tag,result.stderr);restored=json.loads(Path(str(prefix)+'.reconciliation.json').read_text());assert restored['trees']==doc['trees'] and restored['reconciliations']==doc['reconciliations'] and restored['transformations']==doc['transformations'];assert not json.loads(result.stdout)['refitted']
          pairs.append({'id':tag,'exit_code':new_code,'wire_replay_error':difference})
    result={'status':'passed','paired_cases':len(pairs),'wire_Decimal80_replays':len(pairs),'fixed_state_restorations':len(pairs),'max_absolute_wire_replay_error':max_error,'baseline_sha256':hashlib.sha256(a.baseline.read_bytes()).hexdigest(),'aioi_sha256':hashlib.sha256(a.aioi.read_bytes()).hexdigest(),'cases':pairs,'limits':'One four-copy fixture. Default scientific scores, solver and search counters are exact; new state/document fields are intentional additive output.'};a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='cases'}))
if __name__=='__main__':main()
