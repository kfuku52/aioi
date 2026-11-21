"""Measure all predeclared model searches, including per-family codon calibration."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import tempfile
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from common import (HERE, OUT, PRIOR_OUT, BASE, SUFFIX, SETTINGS, METHODS, TYPES, encode_views, fair, source_check, inputs,
                    key, command, sha, multi, matrix_file, fixed_suffix, generax_events, native_events,
                    reconciled_G, parse, summary)


def work(task, cases, engines, *, view_builder=encode_views):
    panel, family, dt, method, setting = task
    row=dict(panel=panel,family=family,type=dt,method=method,setting=setting,mode='ml',stages=[])
    c=cases[panel,family]
    rec=method.split('_')[1]
    native=method.startswith('aioi')
    model=BASE[dt]+SUFFIX[setting]
    def launch(args,label):
        remaining=180.-sum(s['wall'] for s in row['stages'])
        cost,stdout,stderr=command(args,d,remaining)
        row['stages'].append(dict(label=label,args=[str(a).replace(str(d),'$TMP') for a in args],**cost))
        if cost['status']!='success':
            row.update(status=cost['status'],detail=(stdout[-400:]+stderr[-800:]).replace(str(d),'$TMP'))
            return None
        return stdout
    try:
        with tempfile.TemporaryDirectory(prefix='aioi-asrv-') as temp:
            d=Path(temp)
            views,_=view_builder(c)
            assert all(hashlib.sha256(v.encode()).hexdigest()==c['view_sha'][k] for k,v in views.items())
            content={'seq':views['multistate'] if dt=='codon' and not native else views[dt], 'native_seq':views[dt],
                     'st':c['species'], 'nj':c['initial'],'map':'gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(c['mapping'].items())),
                     'links':''.join(f'{g} {s}\n' for g,s in sorted(c['mapping'].items())),
                     'dtl':json.dumps(dict(duplication=.1,loss=.2,transfer=.1 if 'T' in rec else 0.))}
            for name,v in content.items():(d/name).write_text(v)
            args0=['--species-tree',d/'st','--gene-tree',d/'nj','--mapping',d/'map','--datatype',dt,'--model',model]
            if native:
                args=[engines['aioi'],'infer',*args0,'--alignment',d/'seq','--reconciliation',rec,'--parameter-mode','ml',
                      '--root-search','all','--topology-moves','spr','--spr-radius','2','--candidate-refinements','2',
                      '--max-rounds','1000','--max-evaluations','500000','--threads','1','--seed','0','--root-support','off',
                      '--support-draws','0','--event-support','off','--traceback-mode','viterbi_derivation','--dtl-parameters',d/'dtl']
                if 'X' in rec:args+=['--x-rate','auto']
                if (dt,rec,setting)==('dna','DTLX','equal'):args+=['--terminal-nni','off']
                result=launch(args,'search')
                if result is None:return row
                doc=json.loads(result)
                assert doc['status']=='success' and doc['model']['substitution']==model
                row.update(tree=doc['outputs']['gene_tree_newick'],events=native_events(doc['outputs']['reconciliation_document']),
                           scores=doc['scores'],model=doc['model'],stop=doc['search']['stop_reason'])
            else:
                if dt=='codon':
                    result=launch([engines['aioi'],'evaluate',*args0,'--alignment',d/'native_seq','--parameter-mode','ml',
                                   '--reconciliation','none','--root-support','off'],'calibrate_GY94')
                    if result is None:return row
                    cal=json.loads(result)['model']
                    assert cal['substitution']==model
                    row['calibration']=cal
                    matrix_file(d/'Q',cal['codon_composition'],cal['kappa'],cal['omega'])
                    model=multi(d/'Q')+fixed_suffix(cal,setting)
                    row['matrix_sha256']=sha(d/'Q')
                row['requested_model']=model.replace(str(d),'$TMP')
                cfg=dict(paths=dict(alignment=str(d/'seq'),initial=str(d/'nj')),model=model)
                (d/'families').write_text(fair.families_text(cfg,d/'links'))
                args=[engines['GeneRax'],'--families',d/'families','--species-tree',d/'st','--geneSearchStrategy','SPR','--max-spr-radius','2',
                      '--rec-model','Undated'+rec,'--transfer-constraint','PARENTS','--seed','0','--dup-rate','0.1','--loss-rate','0.2',
                      '--transfer-rate','0.1','--prefix',d/'g']
                result=launch(args,'search')
                if result is None:return row
                directory=d/'g/results/family'
                base=d/'g/reconciliations'
                xml=base/'family_reconciliated.xml'
                row.update(tree=reconciled_G(xml.read_bytes()),returned_tree=(directory/'geneTree.newick').read_text(),
                           stats=(directory/'stats.txt').read_text(),events=generax_events(xml,base/'family_eventCounts.txt'))
                a,b=[summary(parse(row[k])) for k in ('tree','returned_tree')]
                assert (a[0],a[2])==(b[0],b[2])
            assert summary(parse(row['tree']))[0]==set(c['mapping'])
            assert ('T' in rec or not row['events']['T2']) and ('X' in rec or not row['events']['X'])
            row['status']='success'
    except Exception:
        row.update(status='output-error',detail=traceback.format_exc())
    return row


def tasks(cases):
    jobs=[(panel,family,dt,m,s) for panel,family in sorted(cases) for dt in (TYPES if panel=='original' else ('dna',))
          for m in METHODS for s in SETTINGS]
    random.Random(791305).shuffle(jobs)
    assert len(jobs)==len(set(jobs))==17280
    return jobs


def main():
    prior=source_check()
    cases=inputs()
    jobs=tasks(cases)
    engines={k:v['path'] for k,v in prior['engines'].items()}
    assert len(json.loads((OUT/'qualification.json').read_text()))==18 and all(c['passed'] for c in json.loads((OUT/'qualification.json').read_text()))
    fingerprint=dict(inputs=prior['inputs'],design=sha(HERE/'design.md'),engines=prior['engines'],host=fair.host(),qualification=sha(OUT/'qualification.json'),
        scripts={n:sha(HERE/n) for n in ('common.py','run.py','qualify.py')},prior_scripts=prior['scripts'],
        task_order=hashlib.sha256(json.dumps(jobs).encode()).hexdigest(),families=120,workers=8,
        new_panel_hash=hashlib.sha256(json.dumps([{'family':c['family'],'hash':c['view_sha'],'initial':c['initial'],'mask':c['invariant_columns']}
            for (p,_),c in sorted(cases.items()) if p=='invariant25'],sort_keys=True).encode()).hexdigest())
    manifest=OUT/'protocol.json'
    if manifest.exists():assert json.loads(manifest.read_text())==fingerprint
    else:manifest.write_text(json.dumps(fingerprint,indent=2)+'\n')
    # Each completed batch has a canonical input key set and a digest receipt.
    # launch the next batch immediately as slots free up to avoid waiting for its slowest codon fit.
    size=180
    batches=[jobs[i:i+size] for i in range(0,len(jobs),size)]
    assert len(batches)==96
    todo={}; buffers={}; digests={}; total=Counter()
    for i,b in enumerate(batches):
        path=OUT/f'fits-{i:02d}.jsonl.gz'
        receipt=path.with_suffix('.receipt.json')
        if receipt.exists():
            r=json.loads(receipt.read_text())
            assert r['protocol']==sha(manifest) and r['sha256']==sha(path)
            with gzip.open(path,'rt') as f:rows=list(map(json.loads,f))
            assert sorted(key(x) for x in rows)==sorted(b)
            digests[path.name]=r['sha256'];total.update(x['status'] for x in rows)
        else:
            if path.exists():raise RuntimeError(f'Unreceipted batch {path}')
            todo[i]=b;buffers[i]=[]
    n=sum(total.values())
    with ThreadPoolExecutor(8) as pool:
        futures={pool.submit(work,t,cases,engines):i for i,b in todo.items() for t in b}
        for fut in as_completed(futures):
            i=futures[fut];r=fut.result();buffers[i].append(r);total[r['status']]+=1;n+=1
            if r['status'] in ('failed','output-error') and total[r['status']]<=4:print(r['status'],key(r),r['detail'],flush=True)
            if len(buffers[i])==len(batches[i]):
                assert sorted(key(x) for x in buffers[i])==sorted(batches[i])
                path=OUT/f'fits-{i:02d}.jsonl.gz'
                with gzip.open(path.with_suffix('.partial'),'xt',compresslevel=3) as f:
                    for v in sorted(buffers.pop(i),key=key):f.write(json.dumps(v,separators=(',',':'))+'\n')
                path.with_suffix('.partial').rename(path)
                digests[path.name]=sha(path)
                path.with_suffix('.receipt.json').write_text(json.dumps(dict(protocol=sha(manifest),sha256=digests[path.name]),indent=2)+'\n')
            if n%500==0:print(n,dict(total),flush=True)
    assert len(digests)==96
    (OUT/'inventory.json').write_text(json.dumps(dict(protocol=sha(manifest),digests=digests,statuses=total),indent=2)+'\n')
    print('complete',dict(total),flush=True)

if __name__=='__main__':main()
