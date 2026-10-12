"""Generate independent AsymmeTree DL/DTL/JC data (development only)."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
from collections import Counter
import numpy as np
from asymmetree import treeevolve as te
from asymmetree import seqevolve as se
from asymmetree.utils.phylogenetic_trees import remove_planted_root, to_newick
from trees import nj_start, parse, metrics, self_test


def export(tree, scale=1.0, species=False):
    def visit(v, root=False):
        label = 'S'+str(v.label) if species else str(v.label)
        body = '('+','.join(visit(c) for c in v.children)+')' if v.children else label
        return body if root else body+':'+format(float(v.dist)*scale,'.17g')
    return visit(tree.root,True)+';\n'


def main():
    args = argparse.ArgumentParser(); args.add_argument('--output',type=Path,required=True)
    args.add_argument('--families',type=int,default=12); args.add_argument('--seed',type=int,default=20261012)
    o = args.parse_args(); self_test()
    if (o.output/'datasets.json').exists(): raise RuntimeError('Refusing to replace an existing dataset')
    o.output.mkdir(parents=True,exist_ok=True); datasets = []; families = []; rejections = []
    for regime in ['DL','DTL']:
        for family in range(o.families):
            seed = o.seed+10000*(regime=='DTL')+100*family
            np.random.seed(seed)
            species = te.species_tree_n_age(8,1.0,model='yule')
            accepted = None
            for attempt in range(10000):
                gene = te.dated_gene_tree(species,dupl_rate=.35,loss_rate=.35,
                        hgt_rate=.35 if regime=='DTL' else 0.0,prohibit_extinction=False,replace_prob=0.0)
                counts = Counter(v.event for v in gene.preorder())
                observed = te.prune_losses(gene); leaves = list(observed.leaves()) if observed.root else []
                visible = Counter(v.event for v in observed.preorder()) if observed.root else Counter()
                # Selection is recorded, and independent of method output.
                reason = None
                if not 6 <= len(leaves) <= 24: reason = 'leaf_count_outside_6_24'
                elif any(len(v.children) not in (0,2) for v in observed.preorder()): reason = 'nonbinary'
                elif visible['D'] < 1: reason = 'no_observable_duplication'
                elif regime=='DTL' and visible['H'] < 1: reason = 'no_observable_transfer'
                if reason:
                    rejections.append({'regime':regime,'family':family,'attempt':attempt,'reason':reason}); continue
                accepted = (gene,observed,counts,visible,attempt); break
            if accepted is None: raise RuntimeError('Simulation selection failed')
            gene,observed,counts,visible,attempt = accepted
            fid = f'{regime.lower()}-{family:02d}'; directory = o.output/'data'/fid; directory.mkdir(parents=True)
            # Keep all event labels and species branch IDs before leaf renaming.
            history = []
            ids = {v:i for i,v in enumerate(gene.preorder())}
            for v,i in ids.items():
                history.append({'node':i,'parent':ids.get(v.parent),'simulator_label':str(v.label),
                    'event':v.event,'reconciliation':v.reconc,'time':float(v.tstamp),
                    'length_time':float(v.dist), 'children':[ids[c] for c in v.children],
                    'transferred':getattr(v,'transferred',None)})
            info = {'family':fid,'regime':regime,'seed':seed,'accepted_attempt':attempt,
                    'species':8,'genes':len(list(observed.leaves())),
                    'all_event_counts':{str(k):v for k,v in counts.items()},
                    'observable_event_counts':{str(k):v for k,v in visible.items()},
                    'events':history,'sequence_scale':.3}
            mapping = {}; observed_labels = {}
            species_history = [{"label":str(v.label),"parent":str(v.parent.label) if v.parent else None,"children":[str(c.label) for c in v.children],"time":float(v.tstamp),"length_time":float(v.dist)} for v in species.preorder()]
            (directory/"species-history.json").write_text(json.dumps(species_history,indent=2)+"\n")
            for i,v in enumerate(observed.leaves()):
                new_label = f'g{i:03d}'; observed_labels[new_label] = {'simulator_label':str(v.label),'species':'S'+str(v.reconc)}
                v.label = new_label; mapping[v.label] = 'S'+str(v.reconc)
            info['observed_gene_labels'] = observed_labels
            (directory/'history.json').write_text(json.dumps(info,indent=2)+'\n')
            # Scale dated gene lengths to substitutions/site and simulate JC69
            # entirely through AsymmeTree, independently of aioi's Q and pruning.
            for v in observed.preorder(): v.dist = float(v.dist)*.3
            evolver = se.Evolver(se.SubstModel('n','JC69')); evolver.evolve_along_tree(observed,start_length=500)
            sequences = {str(v.label):s for v,s in evolver.get_sequences(False).items()}
            species = remove_planted_root(species,inplace=False)
            (directory/'species.nwk').write_text(export(species,species=True))
            (directory/'truth.nwk').write_text(export(observed))
            (directory/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
            (directory/'mapping.link').write_text(''.join(f'{g} {s}\n' for g,s in sorted(mapping.items())))
            for length in [100,500]:
                short = {g:s[:length] for g,s in sequences.items()}; stem = directory/f'sites-{length}'
                fasta = Path(str(stem)+'.fasta'); initial = Path(str(stem)+'.initial.nwk')
                fasta.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                initial.write_text(nj_start(short,seed+length))
                row = {'id':f'{fid}-{length}','family':fid,'regime':regime,'sites':length,'seed':seed,
                       'genes':len(short),'directory':str(directory.resolve()),'alignment':str(fasta.resolve()),
                       'initial':str(initial.resolve()),'initial_metrics':metrics(parse((directory/'truth.nwk').read_text()),parse(initial.read_text()))}
                datasets.append(row)
            families.append({k:v for k,v in info.items() if k!='events'})
    protocol = {'schema':1,'seed':o.seed,'families_per_regime':o.families,'simulator':'AsymmeTree',
        'versions':{p:importlib.metadata.version(p) for p in ['asymmetree','tralda','numpy','scipy']},
        'species_model':'Yule, 8 species, age 1, planted stem retained during gene simulation',
        'gene_time_rates':{'duplication':.35,'loss':.35,'transfer_DL':0,'transfer_DTL':.35},
        'selection':'6-24 observed genes, binary, observable duplication >=1; DTL observable transfer >=1',
        'extinction_constraint':False,'replace_prob':0,'sampling':1,'sequence_model':'JC69, no ASRV, scale 0.3',
        'initialization':'NJ on JC-corrected p-distances, random edge root, no truth-tree input',
        'lengths':[100,500],'paired_lengths':'100-site prefix of the same 500-site alignment',
        'inference_fixed_propensities':{'duplication':.1,'transfer':.1,'loss':.2},
        'eta_fixed_DTLX':.1,'generax_version':'2.1.3','families':families,'rejections':rejections}
    (o.output/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
    (o.output/'datasets.json').write_text(json.dumps(datasets,indent=2)+'\n')
    hashes = {str(p.relative_to(o.output)):hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(o.output.rglob('*')) if p.is_file()}
    (o.output/'input-sha256.json').write_text(json.dumps(hashes,indent=2)+'\n')
    print(json.dumps({'datasets':len(datasets),'families':len(families),'rejected':len(rejections),'output':str(o.output)},indent=2))

if __name__=='__main__': main()
