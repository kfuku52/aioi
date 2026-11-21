"""Run controlled and per-family ML comparisons. Store explicit status for all cells."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
import gzip
import hashlib
import json
from pathlib import Path
import random
import tempfile
import traceback
from panel_input import HERE,OUT,encode_views,records,sha
from models import COMPOSITION,KAPPA,OMEGA,WORK_RATES,WORK_WEIGHTS,gene_model,matrix_file
import fair_compare as fair
from event_accuracy import generax_events,native_events
from rf_power_dcs_inputs import reconciled_G
from latest_six_refresh import METHODS
from trees import parse,summary
from measure import command

TYPES=('dna','aa','codon')
MODELS=dict(dna='JC+R4',aa='LG+R4',codon='GY94+F3X4+R4')
csv=lambda v:','.join(format(x,'.17g') for x in v)

def rowkey(r):
    return tuple(r[k] for k in ('family','type','method','mode'))

def work(payload):
    c,dt,method,mode,binaries=payload
    native=method.startswith('aioi');rec=method.split('_')[1]
    row=dict(family=c['family'],type=dt,method=method,mode=mode,stages=[])
    def launch(args,label):
        clean=[str(v).replace(str(d),'$TMP') for v in args]
        cost,out,err=command(args,d,180.-sum(p['wall'] for p in row['stages']))
        row['stages'].append(dict(label=label,args=clean,**cost))
        if cost['status']!='success':
            row.update(status=cost['status'],detail=(out[-900:]+err[-1200:]).replace(str(d),'$TMP'))
            return None
        return out
    try:
        with tempfile.TemporaryDirectory(prefix='aioi-mcds-') as workdir:
            d=Path(workdir)
            views,_=encode_views(c)
            for k,v in views.items():
                assert hashlib.sha256(v.encode()).hexdigest()==c['view_sha'][k]
            nt=views[dt];msa=views['multistate'] if dt=='codon' and not native else nt
            (d/'seq').write_text(msa);(d/'native_seq').write_text(nt)
            (d/'st').write_text(c['species']);(d/'nj').write_text(c['initial'])
            mapping=sorted(c['mapping'].items())
            (d/'map').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in mapping))
            (d/'links').write_text(''.join(f'{g} {s}\n' for g,s in mapping))
            (d/'dtl').write_text(json.dumps(dict(duplication=.1,loss=.2,transfer=.1 if 'T' in rec else 0.)))
            args0=['--species-tree',d/'st','--gene-tree',d/'nj','--mapping',d/'map','--datatype',dt,'--model',MODELS[dt]]
            fitmode=mode=='ml'
            if native:
                args=[binaries['aioi'],'infer',*args0,'--alignment',d/'seq','--reconciliation',rec,
                    '--parameter-mode','ml' if fitmode else 'fixed','--root-search','all','--topology-moves','spr',
                    '--spr-radius','2','--candidate-refinements','2','--max-rounds','1000','--max-evaluations','500000',
                    '--threads','1','--seed','0','--root-support','off','--support-draws','0','--event-support','off',
                    '--traceback-mode','viterbi_derivation','--dtl-parameters',d/'dtl']
                if not fitmode:
                    args+=['--free-rate-rates',csv(WORK_RATES),'--free-rate-weights',csv(WORK_WEIGHTS)]
                    if dt=='codon':args+=['--omega',str(OMEGA),'--kappa',str(KAPPA),'--codon-frequencies',csv(COMPOSITION)]
                if 'X' in rec:args+=['--x-rate','auto' if fitmode else 'fixed:0.2']
                out=launch(args,'search')
                if out is None:return row
                doc=json.loads(out)
                assert doc['status']=='success' and doc['model']['substitution']==MODELS[dt]
                row.update(tree=doc['outputs']['gene_tree_newick'],scores=doc['scores'],model=doc['model'],
                           stop=doc['search']['stop_reason'],events=native_events(doc['outputs']['reconciliation_document']))
            else:
                rates,weights=WORK_RATES,WORK_WEIGHTS
                if dt=='codon':
                    comp,kappa,omega=COMPOSITION,KAPPA,OMEGA
                    if fitmode:
                        out=launch([binaries['aioi'],'evaluate',*args0,'--alignment',d/'native_seq','--parameter-mode','ml',
                                    '--reconciliation','none','--root-support','off'],'calibrate_GY94')
                        if out is None:return row
                        model=json.loads(out)['model'];row['calibration']=model
                        comp,kappa,omega=model['codon_composition'],model['kappa'],model['omega']
                        rates,weights=model['category_rates'],model['category_weights']
                    matrix_file(d/'Q',comp,kappa,omega)
                    row['matrix_sha256']=sha(d/'Q')
                model=gene_model(dt,d/'Q',rates,weights) if not fitmode or dt=='codon' else MODELS[dt]
                row['requested_model']=model.replace(str(d),'$TMP')
                cfg=dict(paths=dict(alignment=str(d/'seq'),initial=str(d/'nj')),model=model)
                (d/'families').write_text(fair.families_text(cfg,d/'links'))
                args=[binaries['GeneRax'],'--families',d/'families','--species-tree',d/'st','--geneSearchStrategy','SPR',
                      '--max-spr-radius','2','--rec-model','Undated'+rec,'--transfer-constraint','PARENTS','--seed','0',
                      '--dup-rate','0.1','--loss-rate','0.2','--transfer-rate','0.1','--prefix',d/'g']
                if not fitmode:args+=['--dtl-rates-opt','NONE']
                out=launch(args,'search')
                if out is None:return row
                root=d/'g';base=root/'reconciliations'
                xml=base/'family_reconciliated.xml';counts=base/'family_eventCounts.txt'
                returned=(root/'results/family/geneTree.newick').read_text()
                tree=reconciled_G(xml.read_bytes())
                returned_summary=summary(parse(returned));actual=summary(parse(tree))
                assert (returned_summary[0],returned_summary[2])==(actual[0],actual[2])
                stats=(root/'results/family/stats.txt').read_text()
                row.update(tree=tree,returned_tree=returned,stats=stats,events=generax_events(xml,counts))
            assert set(c['mapping'])==summary(parse(row['tree']))[0]
            assert ('T' in rec or not row['events']['T2']) and ('X' in rec or not row['events']['X'])
            row['status']='success'
    except Exception:
        row.update(status='output-error',detail=traceback.format_exc())
    return row

def main():
    p=argparse.ArgumentParser()
    p.add_argument('aioi',type=Path);p.add_argument('generax',type=Path)
    args=p.parse_args()
    binaries={k:v.resolve() for k,v in [('aioi',args.aioi),('GeneRax',args.generax)]}
    seal=json.loads((OUT/'seal.json').read_text());ip=OUT/'inputs.jsonl.gz'
    assert (seal['inputs'],seal['design'])==(sha(ip),sha(HERE/'design.md'))
    data=records(ip)
    tasks=[(c,t,m,mode,binaries) for c in data for t in TYPES for m in METHODS for mode in ('controlled','ml')
           if mode=='controlled' or c['rep']<2]
    assert len(tasks)==2592
    random.Random(219142).shuffle(tasks)
    pending=OUT/'pending.jsonl.gz';target=OUT/'results.jsonl.gz'
    if target.exists():raise FileExistsError(target)
    manifest=dict(inputs=sha(ip),design=seal['design'],engines={k:fair.engine(v) for k,v in binaries.items()},
                  scripts={n:sha(HERE/n) for n in ('search.py','measure.py','models.py','panel_input.py')},
                  workers=8,host=fair.host(),planned=len(tasks))
    (OUT/'protocol.json').write_text(json.dumps(manifest,indent=2)+'\n')
    counter=Counter()
    with gzip.open(pending,'xt',compresslevel=3) as out,ThreadPoolExecutor(8) as pool:
        futures=[pool.submit(work,t) for t in tasks]
        for i,future in enumerate(as_completed(futures),1):
            r=future.result();out.write(json.dumps(r,separators=(',',':'))+'\n');out.flush();counter[r['status']]+=1
            if r['status'] in ('failed','output-error'):print('ERROR',rowkey(r),r['detail'][:450],flush=True)
            if i%100==0:print(i,dict(counter),flush=True)
    pending.rename(target)
    (OUT/'receipt.json').write_text(json.dumps(dict(results=sha(target),protocol=sha(OUT/'protocol.json'),statuses=counter),indent=2)+'\n')
if __name__=='__main__':main()
