"""Independent, prespecified stress cohorts; development-only simulator."""
import argparse, hashlib, importlib.metadata, json, random
from collections import Counter
from pathlib import Path
import numpy as np
from asymmetree import treeevolve as te, seqevolve as se
from asymmetree.utils.phylogenetic_trees import remove_planted_root
from generate import export
from trees import nj_start, parse, self_test
from conditions_metrics import metrics


def design():
    rows = []
    for regime in ['DL', 'DTL']:
        rows.append(dict(name='information-'+regime.lower(), suite='information', regime=regime,
                         families=12, species=8, genes=[6,24], d=.35, l=.35,
                         t=0 if regime=='DL' else .35, scales=[.05,.3,1.2], sites=[50,250,2000], model='JC'))
    for name, regime, d,l,t in [('low-loss','DL',.35,.05,0), ('high-loss','DL',.35,1,0),
                               ('high-duplication','DL',1,.35,0), ('low-transfer','DTL',.35,.35,.05),
                               ('high-transfer','DTL',.35,.35,1), ('high-turnover','DTL',.7,.7,.7)]:
        rows.append(dict(name=name, suite='event-rates', regime=regime, families=8, species=8,
                         genes=[6,24], d=d,l=l,t=t,scales=[.3],sites=[250],model='JC'))
    for model in ['JC+G4','GTR','GTR+G4']:
        for regime in ['DL','DTL']:
            rows.append(dict(name=model.lower().replace('+','-')+'-'+regime.lower(),suite='substitution',
                             regime=regime,families=4,species=8,genes=[6,24],d=.35,l=.35,
                             t=0 if regime=='DL' else .35,scales=[.3],sites=[500],model=model))
    for species,count,bounds in [(16,4,[12,40]),(32,3,[24,72]),(50,2,[80,120])]:
        for regime in ['DL','DTL']:
            rows.append(dict(name=f'size-{species}-'+regime.lower(),suite='size',regime=regime,
                             families=count,species=species,genes=bounds,d=.35,l=.35,
                             t=0 if regime=='DL' else .35,scales=[.3],sites=[250],model='JC'))
    rows.append(dict(name='missing-detection',suite='sampling',regime='DTL',families=8,species=8,
                     genes=[6,24],d=.35,l=.35,t=.35,scales=[.3],sites=[250],model='JC',rho=.6))
    return rows


def random_start(labels, seed):
    rng=random.Random(seed); active=list(sorted(labels))
    while len(active)>1:
        a=active.pop(rng.randrange(len(active)));b=active.pop(rng.randrange(len(active)))
        active.append(f'({a}:0.1,{b}:0.1)')
    return active[0]+';\n'


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--seed',type=int,default=20261023)
    o=p.parse_args();base=o.output.resolve();self_test()
    assert not (base/'datasets.json').exists(),'Existing cohort must remain unchanged'
    base.mkdir(parents=True,exist_ok=True);datasets=[];rejections=[];histories=[]
    # AsymmeTree 2.3.2's GTR constructor is broken (wrong function arity and frequency vector).
    # Use its documented CUSTOM/PAML parser, without patching the installed simulator.
    custom=base/'gtr.paml';custom.write_text('1\n4 1\n1 3 1\n\n0.4 0.1 0.2 0.3\n')
    gtr=se.SubstModel('n','CUSTOM',filename=str(custom))
    assert np.allclose(gtr.freqs,[.4,.1,.2,.3])
    assert np.allclose(gtr.S,[[0,1,4,1],[1,0,1,3],[4,1,0,1],[1,3,1,0]])
    for profile_index, profile in enumerate(design()):
        for family_index in range(profile['families']):
            seed=o.seed+100000*profile_index+100*family_index;np.random.seed(seed)
            species=te.species_tree_n_age(profile['species'],1.0,model='yule')
            for attempt in range(10000):
                gene=te.dated_gene_tree(species,dupl_rate=profile['d'],loss_rate=profile['l'],hgt_rate=profile['t'],
                                         prohibit_extinction=False,replace_prob=0.0)
                observed=te.prune_losses(gene);missed=[]
                if profile.get('rho') and observed.root:
                    for v in list(observed.leaves()):
                        if np.random.random()>profile['rho']:
                            missed.append(dict(label=str(v.label),species=str(v.reconc)));v.event='L'
                    observed=te.prune_losses(observed)
                leaves=list(observed.leaves()) if observed.root else []
                visible=Counter(v.event for v in observed.preorder()) if observed.root else Counter()
                reason=None
                if not profile['genes'][0]<=len(leaves)<=profile['genes'][1]:reason='gene_count'
                elif any(len(v.children) not in (0,2) for v in observed.preorder()):reason='nonbinary'
                elif visible['D']<1:reason='no_observable_duplication'
                elif profile['regime']=='DTL' and visible['H']<1:reason='no_observable_transfer'
                if reason:
                    rejections.append(dict(profile=profile['name'],family=family_index,attempt=attempt,reason=reason));continue
                break
            else:raise RuntimeError('Selection exhausted '+profile['name'])
            fid=f'{profile["name"]}-{family_index:02d}';directory=base/'data'/fid;directory.mkdir(parents=True)
            ids={v:i for i,v in enumerate(gene.preorder())}
            history=[dict(node=i,parent=ids.get(v.parent),event=v.event,reconciliation=v.reconc,
                          time=float(v.tstamp),length_time=float(v.dist),children=[ids[c] for c in v.children],
                          transferred=getattr(v,'transferred',None)) for v,i in ids.items()]
            mapping={};labels={}
            for i,v in enumerate(observed.leaves()):
                new=f'g{i:03d}';labels[new]=dict(simulator_label=str(v.label),species='S'+str(v.reconc))
                v.label=new;mapping[new]='S'+str(v.reconc)
            meta=dict(family=fid,profile=profile['name'],suite=profile['suite'],regime=profile['regime'],seed=seed,
                      species=profile['species'],genes=len(leaves),accepted_attempt=attempt,
                      visible_events=dict(visible),simulation_time_rates={k:profile[k] for k in ['d','l','t']},
                      observed_labels=labels,missed_detection=missed,detection_probability=profile.get('rho',1))
            histories.append(meta);(directory/'history.json').write_text(json.dumps(dict(**meta,events=history),indent=2)+'\n')
            (directory/'species-history.json').write_text(json.dumps([dict(label=str(v.label),parent=str(v.parent.label) if v.parent else None,
                     children=[str(c.label) for c in v.children],time=float(v.tstamp),length_time=float(v.dist)) for v in species.preorder()],indent=2)+'\n')
            inference_species=remove_planted_root(species,inplace=False)
            (directory/'species.nwk').write_text(export(inference_species,species=True))
            (directory/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
            (directory/'mapping.link').write_text(''.join(f'{g} {s}\n' for g,s in sorted(mapping.items())))
            species_names=sorted('S'+str(v.label) for v in inference_species.leaves())
            (directory/'quality.tsv').write_text('species\tdetection_prob\n'+''.join(f'{s}\t{profile.get("rho",1)}\n' for s in species_names))
            for scale_index,scale in enumerate(profile['scales']):
                scaled=observed.copy();
                for v in scaled.preorder():v.dist=float(v.dist)*scale
                np.random.seed(seed+10000+scale_index)
                subst=gtr if profile['model'].startswith('GTR') else se.SubstModel('n','JC69')
                het=se.HetModel(.4,sitewise=True) if '+G' in profile['model'] else None
                evolver=se.Evolver(subst,het_model=het);evolver.evolve_along_tree(scaled,start_length=max(profile['sites']))
                sequences={str(v.label):s for v,s in evolver.get_sequences(False).items()}
                truth=directory/f'truth-scale-{scale}.nwk';truth.write_text(export(scaled))
                for sites in profile['sites']:
                    short={g:s[:sites] for g,s in sequences.items()};stem=directory/f'scale-{scale}-sites-{sites}'
                    fasta=Path(str(stem)+'.fasta');fasta.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                    starts=['NJ','random'] if profile['suite']=='information' and scale==.3 and sites==250 else ['NJ']
                    for start in starts:
                        initial=Path(str(stem)+f'.{start}.nwk')
                        initial.write_text(nj_start(short,seed+sites) if start=='NJ' else random_start(short,seed+20000))
                        condition=f'{profile["suite"]}:{profile["name"]}:{scale}:{sites}:{start}'
                        if profile['suite']=='information':condition=f'information:{scale}:{sites}:{start}'
                        if profile['suite']=='size':condition=f'size:{profile["species"]}'
                        if profile['suite']=='substitution':condition=f'substitution:{profile["model"]}'
                        methods=['aioi','GeneRax'];repetitions=1
                        if profile['suite']=='information' and scale==.3 and sites==250:
                            methods+=['aioi_no_seed','aioi_X'];repetitions=4 if start=='NJ' else 1
                        if profile['suite']=='sampling':methods+=['aioi_rho']
                        datasets.append(dict(id=f'{fid}-s{scale}-n{sites}-{start}',family=fid,suite=profile['suite'],condition=condition,
                            profile=profile['name'],regime=profile['regime'],species=profile['species'],genes=len(short),sites=sites,
                            scale=scale,start=start,model=profile['model'],directory=str(directory),alignment=str(fasta),initial=str(initial),
                            truth=str(truth),seed=seed,methods=methods,repetitions=repetitions,quality=str(directory/'quality.tsv'),
                            initial_metrics=metrics(parse(truth.read_text()),parse(initial.read_text()))))
    protocol=dict(seed=o.seed,design=design(),families=histories,rejections=rejections,
                  versions={p:importlib.metadata.version(p) for p in ['asymmetree','tralda','numpy','scipy']},
                  custom_GTR=dict(frequencies=gtr.freqs.tolist(),exchangeabilities_AC_AG_AT_CG_CT_GT=[1,4,1,1,3,1],Q=gtr.Q.tolist()),
                  Gamma='continuous mean-one Gamma(alpha=0.4) independently per site, approximated by G4 conditional mean bins in both inference tools',
                  lengths='paired prefixes within a family/scale; scales share history but independent sequence draws',
                  missing_detection='Bernoulli rho=0.6 applied to extant copies before selection; sampled truth is contracted',
                  initialization='sequence-only JC-distance NJ, or random pair-coalescence topology with constant branch lengths 0.1; identical input to both tools')
    (base/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n');(base/'datasets.json').write_text(json.dumps(datasets,indent=2)+'\n')
    hashes={str(f.relative_to(base)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(base.rglob('*')) if f.is_file()}
    (base/'input-sha256.json').write_text(json.dumps(hashes,indent=2)+'\n')
    print(json.dumps(dict(families=len(histories),datasets=len(datasets),runs=sum(len(d['methods'])*d['repetitions'] for d in datasets),rejections=len(rejections))))

if __name__=='__main__':main()
