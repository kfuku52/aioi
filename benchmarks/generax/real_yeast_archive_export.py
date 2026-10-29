"""Read verified cold TARs into one compressed SQLite evidence file; never extract."""
import argparse
from collections import Counter
import datetime
import hashlib
import inspect
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import tarfile
import tempfile
import zlib


def digest(data):return hashlib.sha256(data).hexdigest()
def canonical(value):return digest(json.dumps(value,sort_keys=True,separators=(',',':')).encode())
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1048576),b''):h.update(block)
    return h.hexdigest()


class HashReader:
    def __init__(self,path):self.stream=Path(path).open('rb');self.hash=hashlib.sha256();self.bytes=0
    def read(self,n=-1):
        data=self.stream.read(n);self.hash.update(data);self.bytes+=len(data);return data
    def close(self):self.stream.close()


def safe_name(name):
    p=PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts:raise ValueError('Unsafe archive path: '+name)
    return str(p)


def stream_selected(connection,kind,metadata,expected):
    archive=metadata['archive'];path=Path(archive['archive_path'])
    assert path.is_file() and path.stat().st_size==archive['archive_bytes']
    before=path.stat();reader=HashReader(path);seen=set();members=0;selected=0
    try:
        options={'stream':True} if 'stream' in inspect.signature(tarfile.TarFile).parameters else {}
        with tarfile.open(fileobj=reader,mode='r|',**options) as bundle:
            for member in bundle:
                members+=1;name=safe_name(member.name)
                if name not in expected:continue
                if name in seen or not member.isfile():raise ValueError('Duplicate/nonregular selected member: '+name)
                seen.add(name);value=bundle.extractfile(member).read();actual=digest(value)
                if expected[name] is not None and actual!=expected[name]:raise ValueError('Frozen inventory mismatch: '+name)
                connection.execute('INSERT INTO files VALUES(?,?,?,?,?)',(kind,name,actual,len(value),zlib.compress(value,6)))
                selected+=1
                if selected%1000==0:connection.commit()
                if selected%10000==0:print(dict(archive=kind,selected_files=selected,extracted_files=0),flush=True)
        # Include TAR padding/end blocks in the official whole-archive identity.
        while reader.read(1048576):pass
        assert reader.hash.hexdigest()==archive['archive_sha256'],'Whole archive hash mismatch'
        assert reader.bytes==archive['archive_bytes']
    finally:reader.close()
    after=path.stat();assert (before.st_size,before.st_mtime_ns,before.st_ino)==(after.st_size,after.st_mtime_ns,after.st_ino)
    if seen!=set(expected):raise ValueError('Missing selected members: '+repr(sorted(set(expected)-seen)[:10]))
    connection.commit()
    return dict(archive_path=str(path),archive_sha256=archive['archive_sha256'],archive_bytes=archive['archive_bytes'],
        members_scanned=members,selected_files=selected,all_selected_content_hashes_checked=True,extracted_files=0)


def export(base,runs_metadata,heldout_metadata,output):
    if os.environ.get('JOB_ID'):
        assert os.environ.get('NSLOTS')=='1'
        allowed=sorted(os.sched_getaffinity(0));assert 1<=len(allowed)<=2;os.sched_setaffinity(0,{allowed[0]})
    p=json.loads((base/'protocol.json').read_text());receipts=json.loads((base/'execution/confirmation/results.json').read_text())
    chosen=[r for r in receipts if r['repetition']==0 and (r['profile']=='full' or r['profile'].startswith('cv'))]
    assert len(chosen)==8400
    expected={};lookup={}
    for r in chosen:
        assert r['measurement']['status']=='success'
        # Use the frozen key implementation's exact JSON canonicalization.
        assert canonical(r['key'])==r['key_sha256']
        folder=Path(r['measurement']['folder']).name;lookup[r['family'],r['profile'],r['method']]=r
        names=['aioi.run.json'] if r['method'].startswith('aioi') else ['generax/results/family/stats.txt','generax/reconciliations/family_reconciliated.xml'] if r['method'].startswith('GeneRax') else ['iqtree.iqtree']
        for name in names:expected[folder+'/'+name]=r['inventory'][name]
    held_expected={}
    for family in p['family_order']:
        for k in range(5):
            for method in p['design']['methods']:
                stem=family+'-cv'+str(k)+'-'+method
                for name in ['receipt.json','adapter.json']+[stage+'/eval.'+suffix for stage in ('train','test') for suffix in ('iqtree','treefile','sitelh')]:held_expected[stem+'/'+name]=None
    assert len(expected)==10800 and len(held_expected)==56000
    scratch=Path(os.environ.get('TMPDIR','/tmp')).resolve()
    # The shared HOME must never receive per-member output or the live DB journal.
    home=Path.home().resolve();assert not scratch.is_relative_to(home)
    filesystem=None
    if os.environ.get('JOB_ID'):
        mounts=[]
        for line in Path('/proc/mounts').read_text().splitlines():
            parts=line.split();mount=Path(parts[1].replace('\\040',' '))
            if scratch.is_relative_to(mount):mounts.append((len(mount.parts),parts[2]))
        filesystem=max(mounts)[1]
        assert filesystem in ('tmpfs','ramfs','ext4','xfs','btrfs','overlay'),('TMPDIR is not a verified local filesystem',filesystem)
        assert scratch.stat().st_dev!=output.parent.stat().st_dev
    if output.exists():raise FileExistsError('Preserve an existing diagnostic database')
    with tempfile.TemporaryDirectory(prefix='aioi-archive-diagnosis-',dir=scratch) as temporary:
        database=Path(temporary)/'evidence.sqlite';connection=sqlite3.connect(database)
        connection.execute('PRAGMA journal_mode=DELETE');connection.execute('PRAGMA synchronous=FULL')
        connection.execute('CREATE TABLE files(kind TEXT,path TEXT,sha256 TEXT,size INTEGER,data_zlib BLOB,PRIMARY KEY(kind,path))')
        connection.execute('CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT)')
        for key,value in [('protocol',p),('receipts',chosen)]:connection.execute('INSERT INTO metadata VALUES(?,?)',(key,json.dumps(value,separators=(',',':'))))
        audits={}
        for kind,meta,selection in [('runs',runs_metadata,expected),('heldout',heldout_metadata,held_expected)]:
            m=json.loads(meta.read_text());assert m['request']['phase']=='archive'
            audits[kind]=stream_selected(connection,kind,m,selection)
            audits[kind]['archive_metadata_sha256']=sha(meta)
        # Validate the held-out bytes against the original stage receipts after streaming.
        def get(kind,name):
            row=connection.execute('SELECT sha256,data_zlib FROM files WHERE kind=? AND path=?',(kind,name)).fetchone();assert row
            value=zlib.decompress(row[1]);assert digest(value)==row[0];return value
        held_checks=0
        for family in p['family_order']:
            for k in range(5):
                for method in p['design']['methods']:
                    stem=family+'-cv'+str(k)+'-'+method;receipt=json.loads(get('heldout',stem+'/receipt.json'));assert len(receipt['steps'])==2
                    for step in receipt['steps']:
                        stage=step['stage'];assert step['measurement']['status']=='success'
                        key=step['key'];assert canonical(key)==step['key_sha256']
                        for suffix in ('iqtree','treefile','sitelh'):
                            name='eval.'+suffix;assert digest(get('heldout',stem+'/'+stage+'/'+name))==step['inventory'][name]
                        assert key['engine']==p['engines']['IQTree']
                    adapter=json.loads(get('heldout',stem+'/adapter.json'));source=lookup[family,'cv'+str(k),method]
                    tree='aioi.gene_tree.nwk' if method.startswith('aioi') else 'iqtree.treefile' if method=='IQTree_ML' else 'generax/results/family/geneTree.newick'
                    assert adapter['source_sha256']==source['inventory'][tree]
                    held_checks+=1
        provenance=dict(status='passed',finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_protocol_sha256=sha(base/'protocol.json'),
            source_results_sha256=sha(base/'execution/confirmation/results.json'),archives=audits,heldout_receipts_checked=held_checks,
            files_in_database=connection.execute('SELECT count(*) FROM files').fetchone()[0],native_inference_changed=False,
            extracted_files=0,live_database_location='node-local TMPDIR',output_shared_files=1,exporter_sha256=sha(Path(__file__)),
            scheduler_job=os.environ.get('JOB_ID'),slots=os.environ.get('NSLOTS'),temporary_path=str(scratch),
            temporary_filesystem=filesystem,
            temporary_device=scratch.stat().st_dev,shared_output_device=output.parent.stat().st_dev)
        connection.execute('INSERT INTO metadata VALUES(?,?)',('export_validation',json.dumps(provenance)));connection.commit()
        assert connection.execute('PRAGMA integrity_check').fetchall()==[('ok',)];connection.close()
        output.parent.mkdir(parents=True,exist_ok=True);partial=output.with_suffix(output.suffix+'.partial')
        if partial.exists():raise FileExistsError('Preserve an incomplete diagnostic database')
        shutil.copyfile(database,partial);assert sha(database)==sha(partial)
        os.replace(partial,output)
    print(dict(status='passed',database=str(output),database_sha256=sha(output),records=provenance['files_in_database'],extracted_files=0),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-base',type=Path,required=True);parser.add_argument('--runs-metadata',type=Path,required=True)
    parser.add_argument('--heldout-metadata',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();export(args.source_base.resolve(),args.runs_metadata.resolve(),args.heldout_metadata.resolve(),args.output.resolve())
