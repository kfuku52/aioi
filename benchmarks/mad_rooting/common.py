"""Shared helpers for the MAD benchmark. Native inference does not import this module."""
import copy
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import resource
import signal
import sqlite3
import subprocess
import sys
import threading
import time

import numpy as np

from metrics import generax_history, native_history
from trees import parse

sys.path.append(str(Path(__file__).resolve().parents[1] / 'generax'))
from event_confidence_study import forward
from fair_compare import engine


def cpu_name():
    if sys.platform == 'darwin':
        return subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'],text=True).strip()
    return platform.processor() or platform.machine()

METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DLX','aioi_DTL','aioi_DTLX')

THREADS = dict(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
               VECLIB_MAXIMUM_THREADS='1', MKL_NUM_THREADS='1', LC_ALL='C')

def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()

def dump(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n")

def command(method,binary,inputs,output,*,fixed=False,model='GTR+G4',datatype='dna'):
    if method not in METHODS:
        raise ValueError('Unregistered method')
    inputs,output=Path(inputs),Path(output);reconciliation=method.split('_')[1]
    mapping=json.loads((inputs/'mapping.json').read_bytes())
    output.mkdir(parents=True,exist_ok=True)
    if method.startswith('aioi_'):
        rates=output/'initial-rates.json'
        dump(rates,dict(duplication=.1,transfer=.1 if reconciliation in ['DTL','DTLX'] else 0,loss=.1))
        argv=[str(binary),'evaluate' if fixed else 'infer','--species-tree',str(inputs/'species.nwk'),
              '--gene-tree',str(inputs/'initial.nwk'),'--alignment',str(inputs/'alignment.fasta'),
              '--mapping',str(inputs/'mapping.tsv'),'--datatype',datatype,'--model',model,
              '--parameter-mode','ml','--reconciliation',reconciliation,'--dtl-parameters',str(rates),
              '--threads','1','--seed','0','--traceback-mode','viterbi_derivation','--event-inference','off',
              '--prefix',str(output/'aioi')]
        if reconciliation.endswith('X'):
            argv+=['--x-rate','auto','--x-penalty','0','--x-activation-penalty','0']
        if not fixed:
            # Preserve the standing protocol's 29 final/diagnostic reserve.
            # The actual grand total is independently checked, never assumed.
            argv+=['--root-search','all','--root-support','off','--topology-moves','spr','--spr-radius','5',
                   '--candidate-refinements','24','--max-evaluations','499971','--max-rounds','100']
        return argv
    link=output/'mapping.link'
    # Preserve the verified standing harness's gene-space-species adapter.
    link.write_text(''.join(g+' '+s+'\n' for g,s in sorted(mapping.items())))
    config=output/'families.txt'
    config.write_text('[FAMILIES]\n- family\nstarting_gene_tree = '+str(inputs/'initial.nwk')+
                      '\nalignment = '+str(inputs/'alignment.fasta')+'\nmapping = '+str(link)+
                      '\nsubst_model = '+model+'\n')
    argv=[str(binary),'--families',str(config),'--species-tree',str(inputs/'species.nwk'),
          '--strategy','EVAL' if fixed else 'SPR','--rec-model','Undated'+reconciliation,
          '--prefix',str(output/'generax'),'--seed','0','--max-spr-radius','5',
          '--dup-rate','0.1','--loss-rate','0.1','--transfer-rate','0.1','--transfer-constraint','PARENTS']
    if fixed:argv+=['--enforce-gene-tree-root']
    return argv

def validate(folder,method,mapping):
    folder=Path(folder)
    if method.startswith('aioi_'):
        d=json.loads((folder/'aioi.run.json').read_bytes())
        model=d['model'];scores=d['scores']
        if model['reconciliation']!=method.split('_')[1] or model['parameter_mode']!='ml' or model['criterion']!='ml':
            raise ValueError('Native model/criterion changed')
        if model['datatype']!='dna' or model['substitution']!='GTR+G4' or len(model['category_rates'])!=4:
            raise ValueError('Native substitution/Gamma configuration changed')
        if model['x_penalty'] or model['x_activation_penalty'] or d['runtime']['threads']!=1:
            raise ValueError('Native penalty/thread configuration changed')
        if not scores['feasible'] or not all(math.isfinite(scores[k]) for k in ['log_sequence','log_reconciliation','objective_value']):
            raise ValueError('Nonfinite/infeasible native likelihood')
        total=d.get('search',{}).get('evaluations',0)+d.get('search',{}).get('final_verification_evaluations',0)+(d.get('parameter_diagnostics') or {}).get('diagnostic_evaluations',0)
        if total>500000:
            raise ValueError('Actual total evaluations exceeds registered ceiling')
        doc=d['outputs']['reconciliation_document'];h=native_history(doc,mapping)
        if d['reconciliation_state']['mapping']!=mapping:raise ValueError('Native emitted mapping changed')
        if d['traceback']['max_absolute_replay_difference']>d['traceback']['verification_tolerance']:
            raise ValueError('Representative history replay outside tolerance')
        events=Counter(e['type'] for e in doc['reconciliations'][0]['events'])
        tree=(folder/'aioi.gene_tree.nwk').read_text();nodes,_=parse(tree)
        if {n['label'] for n in nodes if not n['children']}!=set(mapping):raise ValueError('Native G leaf inventory changed')
        return dict(history=h,model=model,scores=scores,total_evaluations=total,event_counts=dict(events),
                    tree=tree,history_sha256=sha(folder/'aioi.run.json'))
    path=folder/'generax/reconciliations/family_reconciliated.xml'
    h=generax_history(path.read_bytes(),mapping)
    tree=folder/'generax/results/family/geneTree.newick'
    if not tree.is_file():
        raise ValueError('Missing GeneRax inferred G')
    nodes,_=parse(tree.read_text())
    if {n['label'] for n in nodes if not n['children']}!=set(mapping):raise ValueError('GeneRax G leaf inventory changed')
    diagnostics={}
    for line in (folder/'generax/stats.txt').read_text().splitlines():
        k,v=line.split(':',1);diagnostics[k]=float(v.strip())
    if set(diagnostics)!={'JointLL','LibpllLL','RecLL'} or not all(math.isfinite(v) for v in diagnostics.values()):
        raise ValueError('GeneRax likelihood diagnostics missing/nonfinite')
    # GeneRax2.1.3 prints these fields to6significantdigits; do not impose an
    # impossible full-precision identity or compare raw scores across engines.
    rounding=sum(.5*10**(math.floor(math.log10(abs(v)))-5) for v in diagnostics.values() if v)
    if abs(diagnostics['JointLL']-diagnostics['LibpllLL']-diagnostics['RecLL'])>rounding+1e-8:
        raise ValueError('GeneRax rounded likelihood components inconsistent')
    return dict(history=h,tree=tree.read_text(),history_sha256=sha(path),total_evaluations=None,
                event_counts=dict(T=len(h.transfers)),scores=dict(log_sequence=diagnostics['LibpllLL'],
                    log_reconciliation=diagnostics['RecLL'],objective_value=diagnostics['JointLL'],
                    printed_rounding_bound=rounding))

def init_db(path):
    assert not path.exists(), 'Preserve old executions'
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE results(family TEXT,method TEXT,record_json TEXT,PRIMARY KEY(family,method))')
    db.execute('CREATE TABLE files(family TEXT,method TEXT,path TEXT,sha256 TEXT,size INTEGER,gzip BLOB,PRIMARY KEY(family,method,path))')
    return db

def capture(db, f, m, root):
    for p in sorted(root.rglob('*')):
        if p.is_file():
            raw = p.read_bytes(); packed = gzip.compress(raw, mtime=0)
            assert gzip.decompress(packed) == raw
            db.execute('INSERT INTO files VALUES(?,?,?,?,?,?)',
                       (f,m,str(p.relative_to(root)),hashlib.sha256(raw).hexdigest(),len(raw),packed))

def execute(argv, folder, seconds, *, env=None, cwd=None, memory_bytes=None):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    def limits():
        if memory_bytes is not None:resource.setrlimit(resource.RLIMIT_AS,(memory_bytes,memory_bytes))
    expired=threading.Event()
    with (folder/'stdout.log').open('wb') as out,(folder/'stderr.log').open('wb') as err:
        started=time.monotonic()
        child=subprocess.Popen(list(map(str,argv)),stdout=out,stderr=err,env=env,cwd=cwd,
                               start_new_session=True,preexec_fn=limits if memory_bytes is not None else None)
        def deadline():
            expired.set()
            try:os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:pass
        timer=threading.Timer(max(0,seconds-(time.monotonic()-started)),deadline)
        timer.start()
        try:
            _,status,usage=os.wait4(child.pid,0)
            elapsed=time.monotonic()-started
            child.returncode=os.waitstatus_to_exitcode(status)
        finally:
            timer.cancel();timer.join()
    return dict(argv=list(map(str,argv)),exit_code=child.returncode,timed_out=expired.is_set(),
                wall_seconds=elapsed,cpu_seconds=usage.ru_utime+usage.ru_stime,
                peak_RSS_bytes=int(usage.ru_maxrss)*(1 if sys.platform=='darwin' else 1024),
                measurement='blocking-wait4-child-and-waited-descendants-deadline-timer',
                rss_definition='command maximum; not sum of concurrent descendant RSS')

def newick(n,root=True):
    value=n['label'] if not n['children'] else '('+','.join(newick(c,False) for c in n['children'])+')'
    return value+(';' if root else ':'+format(n['length'],'.17g'))

def species(index):
    if index%2==0:return '(((S0:0.04,S1:0.04):0.04,(S2:0.04,S3:0.04):0.04):0.04,((S4:0.04,S5:0.04):0.04,(S6:0.04,S7:0.04):0.04):0.04);'
    t='(S0:0.04,S1:0.04)'
    for i in range(2,8):t='('+t+':0.04,S'+str(i)+':'+format(.04*i,'.8g')+')'
    return t+';'

def sequences(g,sites,rng):
    out={};alphabet=np.array(list('ACGT'))
    def visit(n,parent,root=False):
        x=parent if root else np.where(rng.random(sites)<math.exp(-4*n['length']/3),parent,rng.integers(4,size=sites))
        if not n['children']:out[n['label']]=''.join(alphabet[x]);return
        for c in n['children']:visit(c,x)
    visit(g,rng.integers(4,size=sites),True);return out

def scientific_run(r):
    r=copy.deepcopy(r)
    for k in ['arguments','runtime']:r.pop(k,None)
    for v in r.get('inputs',{}).values():
        if isinstance(v,dict):v.pop('path',None)
    r.get('traceback',{}).pop('seconds',None)
    return r
