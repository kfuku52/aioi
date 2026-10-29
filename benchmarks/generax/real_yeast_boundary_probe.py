"""Rescore DL states at the DTL T=0 boundary using stdout-only evaluate calls."""
import argparse
from collections import Counter
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import zlib


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()


def probe(evidence_path,source_base,output):
    assert os.environ.get('NSLOTS')=='1';allowed=sorted(os.sched_getaffinity(0));assert len(allowed)<=2;os.sched_setaffinity(0,{allowed[0]})
    source=sqlite3.connect('file:'+str(evidence_path.resolve())+'?mode=ro&immutable=1',uri=True)
    assert source.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
    p=json.loads(source.execute('SELECT value FROM metadata WHERE key=?',('protocol',)).fetchone()[0]);receipts=json.loads(source.execute('SELECT value FROM metadata WHERE key=?',('receipts',)).fetchone()[0])
    engine=p['engines']['aioi'];binary=Path(engine['path'])
    def engine_check():
        assert sha(binary)==engine['executable_sha256']
        for path,h in engine['libraries'].items():assert sha(path)==h
    engine_check();data={r['family']:r for r in p['datasets'] if r['phase']=='confirmation'}
    lookup={(r['family'],r['profile'],r['method']):r for r in receipts}
    def load(r):
        name=Path(r['measurement']['folder']).name+'/aioi.run.json';h,blob=source.execute('SELECT sha256,data_zlib FROM files WHERE kind=? AND path=?',('runs',name)).fetchone();value=zlib.decompress(blob)
        assert hashlib.sha256(value).hexdigest()==h==r['inventory']['aioi.run.json'];return json.loads(value)
    candidates=[]
    for family in sorted(data):
        for profile in ('full','cv0','cv1','cv2','cv3','cv4'):
            a,b=[load(lookup[family,profile,m]) for m in ('aioi_DL','aioi_DTL')]
            gap=b['scores']['objective_value']-a['scores']['objective_value']
            candidates.append(dict(family=family,profile=profile,stratum=data[family]['stratum'],original_DL_scores=a['scores'],original_DTL_joint=b['scores']['objective_value'],
                original_gap=gap,negative=gap<-1e-8,gene_tree=a['outputs']['gene_tree_newick'],parameters=a['model']['dtl_parameters']))
    bad=[r for r in candidates if r['negative']];controls=[]
    for stratum in ('single_copy','multi_copy'):
        eligible=[r for r in candidates if not r['negative'] and r['stratum']==stratum]
        controls+=sorted(eligible,key=lambda r:hashlib.sha256(('2026102732:'+r['family']+':'+r['profile']).encode()).hexdigest())[:10]
    selected=bad+controls;assert len(candidates)==1200 and len(controls)==20
    temporary=Path(os.environ['TMPDIR']).resolve();mounts=[]
    for line in Path('/proc/mounts').read_text().splitlines():
        parts=line.split();mount=Path(parts[1].replace('\\040',' '))
        if temporary.is_relative_to(mount):mounts.append((len(mount.parts),parts[2]))
    filesystem=max(mounts)[1];assert filesystem in ('xfs','ext4','tmpfs','ramfs','overlay','btrfs') and temporary.stat().st_dev!=output.parent.stat().st_dev
    assert not output.exists();results=[];peak=0
    with tempfile.TemporaryDirectory(prefix='aioi-DL-boundary-',dir=temporary) as work:
        root=Path(work);db_path=root/'probe.sqlite';db=sqlite3.connect(db_path)
        db.execute('CREATE TABLE evaluations(family TEXT,profile TEXT,model TEXT,command TEXT,stdout_zlib BLOB,stderr_zlib BLOB,PRIMARY KEY(family,profile,model))')
        db.execute('CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT)')
        selection=[{k:r[k] for k in ('family','profile','stratum','original_gap','negative')} for r in selected]
        db.execute('INSERT INTO metadata VALUES(?,?)',('selection',json.dumps(selection)));db.commit()
        def fail(message):
            db.execute('INSERT OR REPLACE INTO metadata VALUES(?,?)',('failure',json.dumps(dict(status='failed',error=message))))
            db.commit();failed=output.with_name('boundary-probe-failed.sqlite');assert not failed.exists();shutil.copyfile(db_path,failed)
            raise RuntimeError(message+'; partial evidence retained in '+str(failed))
        for index,row in enumerate(selected):
            folder=source_base/data[row['family']]['directory'];profile=row['profile']
            for src,dest in [(folder/'species.nwk','species.nwk'),(folder/'mapping.tsv','mapping.tsv'),(folder/(profile+'.fasta'),'alignment.fasta')]:
                value=src.read_bytes();rel=str(src.relative_to(source_base));assert hashlib.sha256(value).hexdigest()==p['input_sha256'][rel];(root/dest).write_bytes(value)
            (root/'gene.nwk').write_text(row['gene_tree']);pars=row['parameters'];assert pars['transfer']==0
            (root/'rates.json').write_text(json.dumps({k:pars[k] for k in ('duplication','transfer','loss')}))
            scores={}
            for model in ('DL','DTL'):
                args=[str(binary),'evaluate','--species-tree',str(root/'species.nwk'),'--gene-tree',str(root/'gene.nwk'),'--alignment',str(root/'alignment.fasta'),
                    '--mapping',str(root/'mapping.tsv'),'--datatype','aa','--model','WAG','--parameter-mode','fixed','--reconciliation',model,
                    '--dtl-parameters',str(root/'rates.json'),'--root-support','off','--threads','1']
                try:run=subprocess.run(args,cwd=root,capture_output=True,timeout=60)
                except subprocess.TimeoutExpired as e:
                    db.execute('INSERT INTO evaluations VALUES(?,?,?,?,?,?)',(row['family'],profile,model,json.dumps(args),zlib.compress(e.stdout or b''),zlib.compress(e.stderr or b'')));fail('Fixed-state call timed out')
                db.execute('INSERT INTO evaluations VALUES(?,?,?,?,?,?)',(row['family'],profile,model,json.dumps(args),zlib.compress(run.stdout),zlib.compress(run.stderr)));db.commit()
                try:
                    assert run.returncode==0,(row['family'],profile,model,run.returncode,run.stderr.decode()[-1000:])
                    document=json.loads(run.stdout);assert document['model']['reconciliation']==model and document['model']['parameter_mode']=='fixed'
                    assert document['model']['dtl_parameters']['transfer']==0
                    scores[model]=document['scores']
                    for key in ('log_sequence','log_reconciliation','objective_value'):
                        assert math.isfinite(scores[model][key])
                        assert abs(scores[model][key]-row['original_DL_scores'][key])<1e-8+abs(scores[model][key])*1e-12,(row['family'],profile,model,key)
                except (AssertionError,ValueError,KeyError) as e:fail(repr(e))
                entries={f.name for f in root.iterdir()};assert entries<={'species.nwk','mapping.tsv','alignment.fasta','gene.nwk','rates.json','probe.sqlite','probe.sqlite-journal'}
                peak=max(peak,len(entries))
            results.append(dict(family=row['family'],profile=profile,negative=row['negative'],original_gap=row['original_gap'],
                boundary_difference=scores['DTL']['objective_value']-scores['DL']['objective_value'],
                replay_difference=scores['DL']['objective_value']-row['original_DL_scores']['objective_value'],
                feasible_DTL_improvement=scores['DTL']['objective_value']-row['original_DTL_joint']))
            if (index+1)%50==0:print(dict(completed_cases=index+1,shared_per_evaluation_files=0),flush=True)
        engine_check()
        result=dict(status='passed',finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Fixed-state identity probe, no optimization or accuracy improvement claimed',
            all_fits_screened=1200,negative_fits=len(bad),negative_families=len({r['family'] for r in bad}),negative_profiles=dict(Counter(r['profile'] for r in bad)),
            deterministic_controls=len(controls),cases=len(selected),evaluate_calls=2*len(selected),
            all_boundary_identities_verified=True,maximum_absolute_boundary_difference=max(abs(r['boundary_difference']) for r in results),
            maximum_absolute_original_replay_difference=max(abs(r['replay_difference']) for r in results),
            recoverable_negative_fits=sum(r['negative'] and r['feasible_DTL_improvement']>1e-8 for r in results),
            node_local_post_evaluation_regular_files_peak=peak,node_local_regular_file_upper_bound=7,temporary_filesystem=filesystem,generated_evaluate_output_files=0,
            shared_per_evaluation_files=0,binary_sha256=engine['executable_sha256'],source_database_sha256=sha(evidence_path),source_protocol_sha256=sha(source_base/'protocol.json'),
            script_sha256=sha(Path(__file__)),scheduler_job=os.environ.get('JOB_ID'),native_inference_source_changed=False,results=results)
        db.execute('INSERT INTO metadata VALUES(?,?)',('validation',json.dumps(result)));db.commit();assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)];db.close()
        partial=output.with_suffix('.partial');assert not partial.exists();shutil.copyfile(db_path,partial);assert sha(partial)==sha(db_path);os.replace(partial,output)
    print({k:v for k,v in result.items() if k!='results'},flush=True)
    print(dict(database_sha256=sha(output),bytes=output.stat().st_size),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--evidence',type=Path,required=True);p.add_argument('--source-base',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();probe(a.evidence.resolve(),a.source_base.resolve(),a.output.resolve())
