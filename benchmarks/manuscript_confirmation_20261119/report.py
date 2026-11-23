"""Write the validation readout after the complete keyed inventory is audited."""
import json
from pathlib import Path
from prepare import REPO, OUT
s=json.loads((OUT/'summary.json').read_text())
groups=s['by_group']
a='aioi_DTL'; b='aioi_DTLX'; m=groups['main']; mv=groups['msc/regime/vertical']; mt=groups['msc/regime/transfer']; discord=groups['msc/discordant-vertical']
p=m['paired']
def diff(a):
    return f"{a[0]:+.3f} ({a[1]:+.3f} to {a[2]:+.3f})"
def n(group,method,k):
    return round(group['arms'][method][k]*group['common'])
def fits(g):
    return ', '.join(f'{k} {v}' for k,v in g.items())
report = [
 '# Independent confirmation of the aioi six-method comparison',
 '',
 'The primary comparison used 1,200 new families across 12 equally sized strata. A separate replacement-transfer experiment used 400 eight-species MSC genealogies. All inputs contained 1,000 nt. Each method received the same NJ tree and sequences for a given family. The design and random seeds were fixed before generation. The original 120-family length series remains a distinct study. These runs used the 0.1.35-dev aioi release build and GeneRax 2.1.3 on one M2 Max. The earlier length series used aioi 0.1.24-dev. Both whole-command wall limits were 120 s. Timings come from one fresh run per input, one thread and up to eight simultaneous families.',
 '',
 f"Scientific inventory: {s['expected']} scheduled fits, {fits(s['status'])}. The analysis checked key and file hashes, sample and event identities, independent unrooted RF calculations, resource measurements and native event replay. Common successes were {m['common']}/1,200 in the main and {groups['msc']['common']}/400 in the MSC panel.",
 '',
 '## Main result',
 '',
 f"Mean normalised RF was {m['arms'][a]['rf']:.5f} under aioi DTL and {m['arms'][b]['rf']:.5f} under DTLX. The family-paired difference was {p['rf']:+.5f}, with a stratified 95% bootstrap interval from {p['rf_ci'][0]:+.5f} to {p['rf_ci'][1]:+.5f}. DTLX had lower RF in {p['wins']} families, equal RF in {p['ties']} and higher RF in {p['losses']}. The truth inventory contained {m['truth_T2']} two-sided transfers in {m['truth_T2_families']} families.",
 '',
 'The following estimates use the fixed six-arm order. Transfer counts are TP/FP/FN. Wall, CPU and peak resident memory are per-family medians.',
 '']
for method in s['methods']:
    o=m['arms'][method];e=o['events']['T2'];report.append(f"- {method.replace('_',' ')}. RF {o['rf']:.5f}, correct root {o['root']:.3f}, T2 F1 {e['f1']:.3f} ({e['tp']}/{e['fp']}/{e['fn']}), duplication F1 {o['events']['D']['f1']:.3f}, observable-loss F1 {o['events']['Lobs']['f1']:.3f}, wall {o['wall']:.3f} s, CPU {o['cpu']:.3f} s, RSS {o['rss']:.1f} MiB.")
report+=['','Each generator includes 600 families.']
for group in ('undated_forward','finite_time_asymmetree'):
    pp=groups['main/'+group]['paired']; report.append(f"- {group}. RF difference {pp['rf']:+.5f} ({pp['rf_ci'][0]:+.5f} to {pp['rf_ci'][1]:+.5f}), improved/tied/worse {pp['wins']}/{pp['ties']}/{pp['losses']}.")
transfer_diff=m['arms'][b]['events']['T2']['f1']-m['arms'][a]['events']['T2']['f1']
report+=['',f"The DTLX minus DTL difference in directional transfer micro-F1 was {transfer_diff:+.3f} (paired stratified 95% interval {p['T2_f1_ci'][0]:+.3f} to {p['T2_f1_ci'][1]:+.3f}). The two models produced identical rooted topologies in {m['same_rooted']['n']} families. In this subset, strict transfer micro-F1 was {m['same_rooted'][a]['f1']:.3f} for DTL and {m['same_rooted'][b]['f1']:.3f} for DTLX.",
'','![Primary confirmation](validation/manuscript-confirmation-20261119/figures/figure6.png)',
'','## Coalescent and replacement-transfer results','',
f"Transfer-free families: {mv['common']} common successes. Imposed donor–recipient pairs: {mt['common']} common successes. Among transfer-free families, {discord['common']} had rooted genealogies discordant with the species tree. Each positive contains a documented single-locus replacement between opposite root clades. The experiment has no biological X-event truth.",
'']
for method in s['methods']:
    report.append(f"- {method.replace('_',' ')}. Any transfer in {n(mv,method,'any_T2')}/{mv['common']} vertical families ({n(discord,method,'any_T2')}/{discord['common']} discordant). Correct/reverse donor pair recovered in {n(mt,method,'direction')}/{n(mt,method,'reverse')} of {mt['common']} positives. At least one incorrect donor pair in {n(mt,method,'wrong_pair')} positives. Any X in {n(mv,method,'any_X')} vertical families.")
report+=['',f"Family-paired DTLX minus DTL differences with 95% bootstrap intervals were {diff(mv['paired']['any_T2'])} for false transfer calls on vertical controls and {diff(mt['paired']['direction'])} for correct direction on implanted transfers. The bootstrap resamples within each population-size stratum. The rate in a model lacking T is structurally zero. The panel uses one sampled allele per species, a balanced eight-tip topology and fixed terminal replacement. It tests the direction recorded for that mechanism.",
'','![Coalescent confirmation](validation/manuscript-confirmation-20261119/figures/figure7.png)',
'','![Twelve independent strata](validation/manuscript-confirmation-20261119/figures/figureS8.png)',
'','[Preregistration and scripts](../benchmarks/manuscript_confirmation_20261119/) · [Family-level data and exact execution evidence](validation/manuscript-confirmation-20261119/).','']
report+=['## Additional software for a subsequent comparison','',
'- AleRax addresses uncertainty in gene-tree topology by combining clades from per-family samples of sequence trees under an undated DTL model. Supply the same fixed species tree; estimate rates independently per family, preregister how sampled event histories become direction calls, and include the tree sampler in the wall and CPU budget. [Morel et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC10990685/)',
'- IQ-TREE 3 provides a sequence-only reference for unrooted RF and elapsed time. Its sequence likelihood under JC supplies no root or reconciliation events. [IQ-TREE 3](https://doi.org/10.1093/molbev/msag117)',
'- TreeFix-DTL with RANGER-DTL provides a parsimony-based alternative for directional events. Freeze rooting and tie handling, and charge estimation of the sequence tree, correction and reconciliation to the pipeline. [Bansal et al.](https://doi.org/10.1093/bioinformatics/btu806)',
'- Notung provides a targeted ILS control through multifurcations in the species tree. A fixed-tree experiment should give every method the same inferred gene tree, and the branch-collapse rule needs an independent definition. [Stolzer et al.](https://doi.org/10.1093/bioinformatics/bts386)',
'','These prospective comparisons have no performance observations in this study.','']
(REPO/'docs/manuscript_confirmation_20261119.md').write_text('\n'.join(report))
