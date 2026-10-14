"""Prespecified fresh DL controls and all-five suite; never select by accuracy."""
import numpy as np
from recipient_nni_study import ROOT,read,dump,sha,undated_history,rename,newick,jc_sequences,species_tree
from trees import nj_start,parse,summary

def generate_dl(base,design):
    rows=[];families=[];attempts=[];seed=design['seed']
    for f in range(4):
        ns=8 if f%2==0 else 16;s=species_tree([f'S{i:02d}' for i in range(ns)],.1,'balanced' if f%2==0 else 'ladder')
        rates=[(.03,0,.1),(.12,0,.2),(.05,0,.15),(.2,0,.3)][f];rng=np.random.default_rng(seed+3000000+f)
        for attempt in range(10000):
            try:h,events,origin=undated_history(s,rng,rates)
            except RuntimeError:attempts.append(dict(family=f,attempt=attempt,accepted=False,reason='event_cap'));continue
            if h and h['children']:
                mapping,old=rename(h)
                if 6<=len(mapping)<=24 and len(set(mapping.values()))>=4:attempts.append(dict(family=f,attempt=attempt,accepted=True));break
            attempts.append(dict(family=f,attempt=attempt,accepted=False,reason='copy_or_species_count'))
        else:raise RuntimeError('DL generation exhausted')
        fid=f'dl-{f:02d}';folder=base/'data'/fid;folder.mkdir()
        (folder/'species.nwk').write_text(s+'\n');truth=folder/'H.nwk';truth.write_text(newick(h)+'\n')
        (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{sp}\n' for g,sp in sorted(mapping.items())))
        meta=dict(family=fid,suite='DL',regime='DL',eta_true=0,generating_rates=rates,events=events,origin=origin,old_labels=old)
        dump(folder/'history.json',meta);families.append(meta)
        seq=jc_sequences(h,500,np.random.default_rng(seed+4000000+f))
        for sites in design['sites']:
            short={g:v[:sites] for g,v in seq.items()};fa=folder/f'n{sites}.fasta';fa.write_text(''.join(f'>{g}\n{v}\n' for g,v in sorted(short.items())))
            gt=folder/f'n{sites}.NJ.nwk';gt.write_text(nj_start(short,seed+5000000+f+sites))
            rows.append(dict(id=f'{fid}-n{sites}',family=fid,suite='DL',regime='DL',sites=sites,start='NJ',eta_true=0,directory=str(folder),alignment=str(fa),initial=str(gt),truth=str(truth),genes=len(mapping),species=ns,model='JC'))
    assert len(rows)==8 and len(families)==4
    dump(base/'dl-datasets.json',rows);dump(base/'dl-generation.json',dict(families=families,attempts=attempts))
    allrows=read(base/'datasets.json')+rows;assert len(allrows)==112 and len({r['family'] for r in allrows})==20
    dump(base/'five-datasets.json',allrows)
    # Inference input inventory includes both cohorts; no copy/modification of
    # old results. All-five sources use the same newly generated directory.
    suite=dict(schema='aioi-five-method-suite-1',description='New families generated after source/binary freeze.112 inputs/20 independent families, DL/pure-X1/DTLX/MSC; all five methods on every input; no outcome selection.',
        sources=[dict(directory=str(base.relative_to(ROOT)),select='all',namespace='fresh',manifest='five-datasets.json')],
        budget_seconds=60.,aioi_total_cap=500000,repetitions=3,seed=0,spr_radius=5,timing_epoch='recipient-nni-heldout-2026122101',
        fresh_family_seed=seed,admission='DL/DTLX count6..24 and observed_species>=4 only; MSC no eta truth; sites/eta/repetitions share family, no independent recount.',
        datasets_manifest='five-datasets.json')
    dump(base/'five-suite.json',suite)
