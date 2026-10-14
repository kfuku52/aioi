"""Frozen1000species/1000gene return-rate panel; includes complete verification.

Three alignment seeds share the declared balanced topology/modulo7 mapping and are
replicates, not three independent evolutionary families. Root prefixes, fixed
tree evaluation and a capped ML run have separate denominators/statuses.
"""
import argparse,json,time,subprocess
from pathlib import Path
from recipient_nni_study import ROOT,EXE,GENERATOR,ENV,read,dump,sha,frozen,scale_command
from final_aggregation_agreement import agreement,numeric_agreement
from fair_compare import execute

def modulo7(folder):
    from trees import parse,summary
    labels=sorted(summary(parse((folder/'species.nwk').read_text()))[0],key=lambda s:int(s[1:]))
    genes=sorted([line.split()[0] for line in (folder/'mapping.tsv').read_text().splitlines()[1:] if line.strip()],key=lambda g:int(g[1:]))
    assert labels==[f'S{i}' for i in range(1000)] and genes==[f'g{i}' for i in range(1000)]
    (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{labels[(i*7)%1000]}\n' for i,g in enumerate(genes)))
    (folder/'quality.tsv').write_text('species\tdetection_prob\n'+''.join(f'{s}\t{.75+.03*(i%8)}\n' for i,s in enumerate(labels)))

def setup(base):
    cfg=read(base/'protocol.json')['design'];cases=[]
    for rep in range(3):
        seed=cfg['seed']+10000+rep;folder=base/'data'/f'return-s1000-g1000-{rep}'
        subprocess.run([str(GENERATOR),'generate','1000','1000','100','balanced','JC','1','off',str(seed),str(folder)],check=True,capture_output=True,env=ENV)
        modulo7(folder)
        dump(folder/'rates.json',dict(duplication=.02,transfer=.01,loss=.3))
        for mode in ['root-prefix','root-full','evaluate']+(['ML'] if rep==0 else []):
            cases.append(dict(id=f'{mode}-{rep}',replicate=rep,mode=mode,seed=seed,species=1000,genes=1000,shape='balanced',directory=str(folder),deadline_seconds=60))
    dump(base/'return-cases.json',cases)

def command(c,m,folder):
    if c['mode'] in ['root-prefix','root-full']:
        args=scale_command(c,m,folder)
        if c['mode']=='root-full':args[args.index('--max-evaluations')+1]='1998'
        return args
    d=Path(c['directory']);args=[str(EXE[m]),'evaluate' if c['mode']=='evaluate' else 'infer',
        '--species-tree',str(d/'species.nwk'),'--gene-tree',str(d/'gene.nwk'),'--alignment',str(d/'alignment.fasta'),
        '--mapping',str(d/'mapping.tsv'),'--species-quality',str(d/'quality.tsv'),'--datatype','dna','--model','JC',
        '--reconciliation','DTLX','--root-support','off','--threads','1']
    if c['mode']=='evaluate':args+=['--parameter-mode','fixed','--dtl-parameters',str(d/'rates.json'),'--x-rate','fixed:0.3']
    else:args+=['--parameter-mode','ml','--x-rate','auto','--root-search','all','--topology-moves','spr','--spr-radius','5',
               '--candidate-refinements','24','--max-evaluations','995','--max-rounds','100','--seed','0','--prefix',str(folder/'aioi')]
    return args

def run(base):
    frozen(base);rows=[]
    for i,c in enumerate(read(base/'return-cases.json')):
        for m in (['baseline','fast'] if i%2==0 else ['fast','baseline']):
            folder=base/'returns'/c['id']/m
            if (folder/'result.json').exists():r=read(folder/'result.json')
            else:
                r=execute(command(c,m,folder),folder,time.perf_counter()+60);r.update(case=c['id'],mode=c['mode'],replicate=c['replicate'],method=m)
                r['returned_verified']=r['exit_code'] in [0,6] and r['finished_before_deadline']
                if r['returned_verified']:
                    path=folder/'aioi.run.json'
                    if c['mode']=='evaluate':dump(path,json.loads((folder/'stdout.log').read_text()))
                    v=read(path);assert v['search']['final_verification_evaluations']==1
                    r['returned_verified']=v['scores']['feasible']
                    r.update(scores=v['scores'],search=v['search'],total_counted=v['search']['evaluations']+1+(v['parameter_diagnostics'] or {}).get('diagnostic_evaluations',0))
                    if c['mode']=='root-prefix':assert r['total_counted']==33
                    if c['mode']=='root-full':assert r['total_counted']==1999 and v['search']['root_candidates']==1997
                    if c['mode']=='evaluate':assert r['total_counted']==2
                    if c['mode']=='ML':assert r['total_counted']<=1024
                dump(folder/'result.json',r)
            rows.append(r);dump(base/'return-results.json',rows)
            print(json.dumps(dict(stage='returns',case=c['id'],method=m,status=r['status'],returned=r['returned_verified'],seconds=r['wall_seconds'],rss=r['process_peak_rss_bytes'])),flush=True)
    frozen(base)

def analyze(base):
    frozen(base);rows=read(base/'return-results.json');panels={};pairs={};deltas=[]
    for r in rows:
        p=panels.setdefault(r['mode'],{}).setdefault(r['method'],dict(total=0,returned=0,success=0,partial=0,timeout=0,failed=0,late=0))
        p['total']+=1;p['returned']+=bool(r['returned_verified']);p[r['status']]+=1
        if r['exit_code'] in [0,6] and not r['finished_before_deadline']:p['late']+=1
        pairs.setdefault(r['case'],{})[r['method']]=r
    for case,p in pairs.items():
        if all(r['returned_verified'] for r in p.values()):
            a,b=[read(Path(p[m]['folder'])/'aioi.run.json') for m in ['baseline','fast']]
            deltas.append(dict(case=case,score_difference=agreement(a,b)))
    dump(base/'return-analysis.json',dict(panels=panels,returned_pair_agreement=deltas,policy='Complete finite verified output within60s; fixed prefixes/evaluation/cappedML separate. No output recovery after kill; three alignment replicates share topology/mapping.'))
    print(json.dumps(panels),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['run','analyze']);p.add_argument('directory',type=Path);o=p.parse_args();globals()[o.stage](o.directory.resolve())
