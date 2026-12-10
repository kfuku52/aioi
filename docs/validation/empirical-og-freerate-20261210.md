# FreeRate inference on ten Triphyophyllum orthogroups

The panel uses the ten registered, intact empirical OGs from the
Triphyophyllum / Ancistrocladus OrthoFinder workspace. They cover 400–600
tips, 1–24 sampled species, 463–963 amino-acid columns and 0.8–86.0%
gaps. Both sequence alphabets use the same gene copies and the same
24-species tree.

The four original DNA trees with incompatible observations connected
by zero-length edges now start with finite GTR+R4 likelihoods.
OG0000042, OG0000035, OG0000057 and OG0000068 initialize 20, 614, 20 and
4 edges, respectively. Only the affected zero-length components are
initialized to 1e-5 substitutions per site when optimizing branches
during DNA inference. A previous inspection showed 3, 73, 22 and 10
incompatible sites in the four families. The other six DNA trees need
no initialization. Linux paired commands with an initial-score budget
reproduced the explicit repaired-reference tree, likelihood,
reconciliation score and trace exactly for all ten cases. The CLI test
also exercises evaluation, fixed branch lengths and a feasible zero
branch next to the conflicting component.

The installed FreeRate optimization preserves the existing objective and
search order. The fitter evaluates the two members of a
finite difference on independent ordinary BEAGLE workspaces when
the work estimate supports it. The optimizer consumes the trials in
its existing order. CPU-time limits and configured memory limits
use the ordinary serial-trial path. The separate SPR experiment uses the edit
frontier between candidates of an immutable source and resets it
when the sequence parameters or the candidate producer change.
BEAGLE's tree-ordered subtree scale sums permit this path. The flat
scale sum keeps its full-tree order. The SPR experiment remains outside
the default build because the reduction in dependency checks did not
produce a stable wall-time reduction on the panel. The tested source
and regression patch are preserved in `spr-frontier-prototype.patch`
in the benchmark directory.

The benchmark compares versions compiled from the same baseline
tree in one Release configuration on each host. Each pair runs
sequentially on the same eight physical cores, alternates which
variant starts first and uses the same hashes for the positively
initialized alignment/tree/mapping files. The matched work limit
is 120,000 charged evaluations per run, with a 240-second search
safety limit. Timing, RSS, likelihood, fitted parameters, tree/trace
hashes and stop reason are recorded for both arms. The original
full-search GeneRax 2.1.3 comparisons remain a separate protocol with
different reconciliation models and are outside this fixed-work speedup.

The initial cluster timing attempt reused incremental-build objects
for some variant names. Those measurements are excluded from
performance conclusions. The replacement build updates extracted
file timestamps before compilation and checks distinct binary hashes
at each cumulative stage. Raw pilot evidence is retained.

The tracked implementation does not include benchmark inputs from the
unpublished project. The hashes and commands are in the external
benchmark directory
`/opt/benchmark/user/local-benchmarks/aioi-og-panel-improvements.XdgMWRJf`.

The native/reference macOS suite passed all 111 tests, including the
finite-DNA initialization contract, exact two-worker finite differences
with an odd evaluation ceiling, and exact BEAGLE scores across skipped
SPR revisions. The three affected ASan/UBSan tests and the focused
ThreadSanitizer branch/model-trial test passed.

The standing GeneRax comparison is the separate shared-ceiling JC DNA
regression. It used 112 inputs in 20 families, one worker and a 60-second
process safety ceiling. The final local binary completed all 336 fresh
aioi runs. The 224 GeneRax runs reused exact-key, inventory-checked
receipts from December 10 at 22:08 JST on the same host and settings.
All 560 outcomes are successful. Compared with the published delivery
comparison, tree hashes, objective values, fitted eta and accuracy
metrics match on every row.

## Paired timing evidence

On Shirokane the 12 uncensored two-worker pairs at 120,000
evaluations all preserved the complete likelihood, parameter and
tree/trace records. The seven DNA pairs improved by 11.2–21.7%
in wall time, with median 18.4%. The five protein pairs improved
by 11.2–19.8%, with median 12.8%. Across these 12 pairs, the
median decrease of the sequence-model-fit scope was 33.3% and
peak RSS increased by 17.4–21.9%. The largest directly observed
RSS increase in these pairs was about 308 MiB.

| Family and model | Whole process, serial → paired trials (s) | Sequence-model fit scope (s) | Peak RSS (MiB) |
| --- | ---: | ---: | ---: |
| OG0000067 GTR+R4 | 89.37 → 70.89 | 52.69 → 33.54 | 664 → 789 |
| OG0000056 GTR+R4 | 139.33 → 109.05 | 75.18 → 43.88 | 1,164 → 1,412 |
| OG0000067 LG+R4 | 153.87 → 134.25 | 60.52 → 38.31 | 990 → 1,187 |
| OG0000068 LG+R4 | 115.29 → 92.47 | 47.36 → 32.37 | 919 → 1,098 |

For two Shirokane protein OGs the serial arm reached the 240-second
search ceiling first. OG0000056 reached 106,859 evaluations in 241.94 s
of process time and the two-worker version reached 119,999 in 227.73 s.
OG0000050 reached 97,870 in 242.03 s and the two-worker version reached
120,000 in 240.26 s. These measurements use different completed work
counts and are excluded from the 120,000-evaluation speed ratios.
The paired 45,000-evaluation repeats reproduced the same scientific
output in both arms. Their wall times were 150.77 versus 127.30 s
for OG0000056 and 163.79 versus 132.12 s for OG0000050.

On storage.example.invalid nine of the first ten completed equally budgeted fit
comparisons were faster, with median wall reduction 12.7%. The GTR+R4
case OG0000068 took 69.72 versus 79.23 s in the first pair and
156.37 versus 108.86 s in reversed execution order. The
Shirokane pair for that same input took 57.14 versus 44.92 s.
All three pairs agree exactly within each pair. The variation makes
the speed of this case sensitive to the measurement conditions.

The SPR frontier prototype reduced full dependency-check rows by
roughly 17–47% over the first five 120,000-evaluation pairs on each host.
Its median elapsed reduction was 1.2% on Shirokane and −2.1% on
storage.example.invalid. The same-work scores and trees were identical. The large
one-species protein family stopped at different evaluation counts
under the 240-second ceiling. At 45,000 evaluations it reproduced
the reference score, fitted state, tree and ordered trace exactly.
Taken together, the Shirokane comparisons verify an equal-work
endpoint for all 20 cases at their tested work limits. Five conditions
compare the SPR prototype at 120,000 evaluations, 12 compare the
installed fit change at 120,000 and three use 45,000 evaluations.
