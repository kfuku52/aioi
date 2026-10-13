"""Independent output/timing audit and static figure for the frozen study."""
import collections, hashlib, json, statistics, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
base=Path(sys.argv[1]).resolve()
read=lambda p:json.loads(p.read_text())
analysis=read(base/'analysis.json')
protocol=read(base/'protocol.json')
rows=read(base/'inference-results.json')
data={d['id']:d for d in read(base/'datasets.json')}
checks=collections.Counter();maximum_window_excess=0.;groups=collections.defaultdict(dict)
for row in rows:
    groups[row['dataset']][row['method']]=row
    if row['exit_code'] not in [0,6]:continue
    folder=Path(row['folder']);record=read(folder/'aioi.run.json')
    assert record['software_name']=='aioi' and record['runtime']['threads']==1
    assert record['model']['criterion']=='ml' and record['model']['x_penalty']==0
    assert record['msc_eta'] is None and record['local_msc'] is None
    assert record['search']['evaluations']+1+record['parameter_diagnostics']['diagnostic_evaluations']<=data[row['dataset']]['total_cap']
    assert record['scores']['objective_value']==sum(record['scores'][k] for k in ['log_sequence','log_reconciliation','log_parameter_prior'])
    checks['run_contracts']+=1
    if row['method']=='on':
        profile=read(folder/'timing.json');p=profile['phases'];c=profile['counters'];total=p['run']['inclusive_seconds']
        assert abs(sum(v['exclusive_seconds'] for v in p.values())-total)<1e-9*max(1,total)
        assert abs(profile['exclusive_sum_seconds']-total)<1e-9*max(1,total)
        assert p['branch_optimization']['inclusive_seconds']+p['dtl_parameter_fit']['inclusive_seconds']<=total+1e-9
        assert p['final_verification']['calls']==1 and p['output']['calls']==1 and p['run']['calls']==1
        assert p['dtl_backend']['calls']>=c['dtl_backends_completed']>=2
        for name,allname in [('iterative','dtl_iterative_solves'),('dense','dtl_dense_solves'),('triangular','dtl_triangular_solves')]:assert c[allname]>=record['solver']['current_parameter_generation_solves'][name]
        for name,allname in [('subtree_hits','dtl_subtree_hits'),('raw_join_hits','dtl_raw_hits'),('joins','dtl_joins'),('clears','dtl_cache_clears')]:assert c[allname]>=record['solver']['current_parameter_generation_cache'][name]
        maximum_window_excess=max(maximum_window_excess,total-row['wall_seconds']);assert total<=row['wall_seconds']+.02
        checks['profile_windows_and_all_generation_counters']+=1
for identifier,group in groups.items():
    valid={m:read(Path(r['folder'])/'aioi.run.json') for m,r in group.items() if r['exit_code'] in [0,6]}
    if len(valid)==3:
        for key in ['model','scores','search','outputs','parameter_diagnostics','seed_diagnostics','dtlx_initialization']:
            assert valid['baseline'][key]==valid['off'][key]==valid['on'][key],(identifier,key)
        assert (Path(group['baseline']['folder'])/'aioi.gene_tree.nwk').read_bytes()==(Path(group['off']['folder'])/'aioi.gene_tree.nwk').read_bytes()==(Path(group['on']['folder'])/'aioi.gene_tree.nwk').read_bytes()
        checks['three_method_exact_states']+=1
for d in read(base/'kernels.json'):
    group={m:read(base/'kernels'/d['id']/m/'result.json') for m in ['off','on']}
    if all(r['exit_code']==0 for r in group.values()):
        records={m:read(Path(r['folder'])/'stdout.log') for m,r in group.items()}
        assert records['off']['checksum']==records['on']['checksum']
        for m,r in records.items():
            assert r['measured_repeats']==d['repeats'] and r['warmups']==1
            assert len(r['samples_seconds'])==d['repeats'] and r['max_edge_log_error']<=1e-7
            if m=='on':
                c=r['profile']['counters'];p=r['profile']['phases'];n=d['repeats']+1
                if d['mode']=='branches':assert p['edge_prepare']['calls']==n*(2*d['genes']-2) and p['edge_derivatives']['calls']==p['edge_prepare']['calls']
                elif d['mode']=='rates':assert c['dtl_backends_completed']==4*n and p['reconciliation_evaluate']['calls']==3*n
                else:assert c['dtl_backends_completed']==n and p['reconciliation_evaluate']['calls']==4*n
        checks['kernel_checksums_counts_and_edge_likelihood']+=1
for key in ['source_sha256','binary_sha256','input_sha256','original_bundle_sha256']:
    for name,expected in protocol[key].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name;checks[key]+=1
result=dict(checks=dict(checks),maximum_profile_minus_external_wall_seconds=maximum_window_excess,original_manifest_files=21,limitations='Returned outputs checked; failures/timeouts retained, no inferred state or timing profile fabricated for missing outputs.')
(base/'independent-verification.json').write_text(json.dumps(result,indent=2)+'\n')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,3,figsize=(13.5,3.8),layout='constrained')
suites=['pure-X1','DTLX','MSC','MLMSC-II'];labels=['Pure X1','DTLX','MSC','DTL + ILS']
families=collections.defaultdict(lambda:collections.defaultdict(list))
for d in analysis['inference_profile_details']:
    if d['cohort']=='archived-performance':families[data[d['dataset']]['suite']][data[d['dataset']]['family']].append((d['branch_fraction'],d['rate_fraction']))
branch=[];rate=[]
for suite in suites:
    values=[tuple(statistics.mean(v[i] for v in family) for i in [0,1]) for family in families[suite].values()]
    branch.append(100*statistics.mean(v[0] for v in values));rate.append(100*statistics.mean(v[1] for v in values))
other=[100-b-r for b,r in zip(branch,rate)];x=list(range(4))
axes[0].bar(x,branch,label='Branch optimization',color='#2376ad')
axes[0].bar(x,rate,bottom=branch,label='DTL/eta fitting',color='#db7b2b')
axes[0].bar(x,other,bottom=[b+r for b,r in zip(branch,rate)],label='Other',color='#bcc4cc')
for i,(b,r) in enumerate(zip(branch,rate)):axes[0].text(i,b/2,f'{b:.0f}%',ha='center',va='center',color='white');axes[0].text(i,b+r/2,f'{r:.0f}%',ha='center',va='center')
axes[0].set(xticks=x,xticklabels=labels,ylim=(0,100),ylabel='Measured run time (%)',title='Inference: family means, partials included')
axes[0].legend(fontsize=8,loc='lower left',bbox_to_anchor=(0,-.34),ncol=2)
for shape,style in [('balanced','-o'),('ladder','--s')]:
    for sites,color in [(100,'#2376ad'),(500,'#db7b2b')]:
        values=sorted([d for d in analysis['kernels'] if d['mode']=='branches' and d['model']=='JC' and d['shape']==shape and d['sites']==sites and (d['species'],d['genes'])!=(128,1000) and d['off_median'] is not None],key=lambda d:d['genes'])
        axes[1].plot([d['genes'] for d in values],[d['off_median'] for d in values],style,color=color,label=f'{shape}, {sites} sites',markersize=4)
axes[1].set(xscale='log',yscale='log',xlabel='Gene leaves',ylabel='Seconds per fixed workload',title='Sequence setup + all-edge profiles (JC)')
axes[1].legend(fontsize=8)
axes[1].text(.98,.04,'1000-leaf ladders: 60 s process cap',transform=axes[1].transAxes,fontsize=8,ha='right')
for shape,style,color in [('balanced','-o','#2376ad'),('ladder','--s','#db7b2b')]:
    values=sorted([d for d in analysis['kernels'] if d['mode']=='rates' and d['shape']==shape and (d['species'],d['genes'])!=(128,1000) and d['off_median'] is not None],key=lambda d:d['species'])
    axes[2].plot([d['species'] for d in values],[d['off_median'] for d in values],style,color=color,label=shape,markersize=4)
axes[2].set(xscale='log',yscale='log',xlabel='Species leaves (gene sizes in report)',ylabel='Seconds per fixed workload',title='Context + 3 backend rebuilds\n+ 3 reconciliation scores')
axes[2].legend(fontsize=8)
axes[2].text(.98,.04,'1000-species ladder: 60 s process cap',transform=axes[2].transAxes,fontsize=8,ha='right')
fig.suptitle('DTLX profiling and scaling: one CPU thread; fixed workloads are not complete inference',fontsize=11)
destination=ROOT/'docs/figures';destination.mkdir(exist_ok=True)
fig.savefig(destination/'dtlx_timing_scaling.png',dpi=180);fig.savefig(destination/'dtlx_timing_scaling.svg')
svg=destination/'dtlx_timing_scaling.svg'
svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
print(json.dumps(result,indent=2))
