"""Same-state check of conditional-root output and unrooted/GTR inference."""
import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from directional_root_study import EXE,read,dump,sha
from final_aggregation_agreement import agreement
from fair_compare import execute
from trees import parse

base=ROOT/'.validation/directional-root/extra';assert not base.exists();base.mkdir(parents=True)
d=read(ROOT/'benchmarks/results/final-aggregation-heldout/datasets.json')[0]
nodes,r=parse(Path(d['initial']).read_text());a,b=nodes[r]['children']
if not nodes[a]['children']:a,b=b,a
def text(i,length=None):
    n=nodes[i];s='('+','.join(text(c) for c in n['children'])+')' if n['children'] else "'"+n['label'].replace("'","''")+"'"
    return s+':'+repr(n['length'] if length is None else length)
unrooted=base/'unrooted.nwk';unrooted.write_text('[&U]('+','.join(text(c) for c in nodes[a]['children'])+','+text(b,nodes[a]['length']+nodes[b]['length'])+');\n')
dump(base/'protocol.json',dict(helper_sha256=sha(Path(__file__)),input=d,policy='First metadata input, same capped ML;12 model/rooting/substitution combinations, conditional-root JSON included; no timing claim.'))
rows=[];pairs=0
for rec in ['DL','DTL','DTLX']:
    for model in ['JC','GTR+G4']:
        for rooting in ['rooted','unrooted']:
            records={}
            for method,exe in EXE.items():
                folder=base/f'{rec}-{model}-{rooting}-{method}'
                args=[str(exe),'infer','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',d['initial'] if rooting=='rooted' else str(unrooted),
                      '--mapping',str(Path(d['directory'])/'mapping.tsv'),'--alignment',d['alignment'],'--datatype','dna','--model',model,
                      '--parameter-mode','ml','--reconciliation',rec,'--root-search','all','--root-support','conditional','--topology-moves','spr',
                      '--spr-radius','5','--candidate-refinements','2','--max-evaluations','2500','--max-rounds','5','--threads','1','--prefix',str(folder/'aioi')]
                if rec=='DTLX':args+=['--x-rate','auto']
                result=execute(args,folder,time.perf_counter()+60);assert result['exit_code'] in [0,6]
                records[method]=read(folder/'aioi.run.json');rows.append(dict(case=f'{rec}-{model}-{rooting}',method=method,status=result['status']))
            agreement(records['baseline'],records['directional'])
            assert records['directional']['root_support'] is not None
            pairs+=1
dump(ROOT/'docs/validation/directional-root-extra.json',dict(status='verified',agreement_pairs=pairs,runs=len(rows),conditional_root_json_agrees=True,rows=rows))
print(json.dumps(dict(status='verified',agreement_pairs=pairs)))
