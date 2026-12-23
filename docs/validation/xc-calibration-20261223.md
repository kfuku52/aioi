# Cross-family calibration of X1 and recurrent conversion

Development experiment, 23 December 2026 · [Frozen design](../../benchmarks/generax/xc_calibrate_20261223.json) · [Cell and subgroup data](xc-calibration-20261223.csv)

**Retain the fixed baseline. No alternative passed the prespecified gates.** Combining the two estimates cut false X calls on X-null observations from 4 to 2 of 128, but exact X hits fell from 111 to 110 of 128. The fitted C mixture localized four more tracts while raising the mean probability of conversion on C-null observations from 0.188 to 0.409. C occurrence prediction got worse overall.

## Held-out results

All four arms use the same 256 observations from **64 independent backgrounds**. Each observation has 13 or 17 rooted candidates. Precision includes false positives from the nulls. The 128 X positives and 128 C positives each include the 64 joint positives. The CSV gives all four truth cells and their subgroups.

| Arm | X-null false blocks / 128 | Exact X TP / FP / FN | Exact X precision / recall | Position precision / recall | Mean RF / rooted RF | Exact unrooted / rooted trees of 256 |
|---|---:|---:|---:|---:|---:|---:|
| base | 4 | 111 / 8 / 17 | .933 / .867 | .950 / .883 | .188 / .195 | 233 / 233 |
| x_only | 3 | 110 / 10 / 18 | .917 / .859 | .933 / .875 | .195 / .219 | 232 / 230 |
| c_only | 3 | 111 / 7 / 17 | .941 / .867 | .958 / .883 | .180 / .188 | 234 / 234 |
| both | 2 | 110 / 9 / 18 | .924 / .859 | .941 / .875 | .188 / .211 | 233 / 231 |

The joint cell explains much of the tradeoff. At X=1,C=1, base and c_only each had **56 correct and 2 false X blocks**. Both arms with X fitting had 55 correct and 5 false blocks. All four arms had 55 correct and 2 false at X=1,C=0. In the X-null cells each calling family had exactly one false block. The respective counts without / with C planted were 1/3, 0/3, 1/2 and 0/2 in table order.

Across both C states, exact X hits with loss were 51/64 for base and c_only and 50/64 for x_only and both. With both copies fully retained, all four had 60/64. On short C-positive families all arms had 29/32 exact X hits and zero false X among 32 X nulls. In the far C-positive group the corresponding hits were 27, 26, 27, 26 of 32, with 2, 2, 1, 1 false X blocks on the 32 nulls.

### What the fits learned

The independent X fit gave weights **.43109, .12224, .24167, .20501** at η values 0, .05, .2, .45. The C fit gave **.34106** to no tract and **.17751, .05410, .19054, .23678** to positive paths at (mean duration, distance) settings (100, .01), (20, .01), (100, .08), (20, .08). These are fitted weights in the restricted model. Even at positive η a family can have no X.

| Arm | X weights | C weights | Mean decoded η on X0 / X1 | X Brier | C Brier | Trees changed vs base |
|---|---|---|---:|---:|---:|---:|
| base | fixed .2 | default | .200 / .200 | .07351 | .09708 | 0 |
| x_only | fitted | default | .059 / .282 | .07388 | .09707 | 5 |
| c_only | fixed .2 | fitted | .200 / .200 | .06961 | .12494 | 1 |
| both | fitted | fitted | .057 / .282 | .07000 | .12490 | 6 |

Under x_only the X Brier score fell from .0309 to .0230 on nulls and rose from .1162 to .1248 on positives. The C fit gave positive paths 65.9% weight despite 50% planted positives. From base to both, C Brier improved on positives (.1508 to .0725) but deteriorated more on nulls (.0434 to .1773). At the 0.5 occurrence cutoff, base flagged 100/128 positives and 3/128 nulls. The combined arm flagged 106 and 15 respectively. **No arm decoded a nonempty tract in any C-null observation.** Integrated occurrence and single-path calls answer different questions.

### Tracts and sites

Changing only X weights left all decoded C paths unchanged within each C setting. Across 128 planted events and 8,352 true directed sites the fitted C weights raised event and site recall. They also increased the number of falsely assigned columns from 242 to 444.

| C weights | Event TP / FP / FN | Event precision / recall | Site TP / FP / FN | Site precision / recall | Mean IoU | Exact events incl. boundaries |
|---|---:|---:|---:|---:|---:|---:|
| Default | 85 / 4 / 43 | .955 / .664 | 7,044 / 242 / 1,308 | .967 / .843 | .602 | 6 / 128 |
| Fitted | 89 / 2 / 39 | .978 / .695 | 7,263 / 444 / 1,089 | .942 / .870 | .621 | 4 / 128 |

| C-positive group | Events | Default hits | Fitted hits | Default / fitted site recall |
|---|---:|---:|---:|---:|
| 12 sites | 32 | 4 | 4 | .109 / .104 |
| 24 sites | 32 | 21 | 23 | .592 / .639 |
| 96 sites | 42 | 40 | 40 | .904 / .918 |
| 144 sites | 22 | 20 | 22 | .916 / .957 |
| Near | 64 | 46 | 46 | .906 / .902 |
| Far | 64 | 39 | 43 | .780 / .837 |
| Short and far | 32 | 11 | 13 | .375 / .462 |
| Terminal | 64 | 41 | 47 | .804 / .891 |
| Ancestral | 64 | 44 | 42 | .880 / .850 |
| Ancestral after loss | 32 | 22 | 20 | .851 / .789 |

Each length count includes both X states of a background. The smallest length had only four localized events under either setting. All 32 inherited loss observations had extra opportunities on the selected tree. Every correct match there needs a singleton ancestral endpoint excluded by the original internal-edge LCA rule. Expanded eligibility is shared by all arms, so its incremental effect is unidentified.

On the 128 C positives, the mean absolute discrepancy between the conditional **mean duration** and the realized length went from 49.88 to 24.62 columns under both fits. This compares the mean of a geometric distribution with one realized interval. It is a descriptive proxy, separate from endpoint accuracy. The fitted means averaged 48.73 on short tracts and 94.70 on long ones. Distance MAE fell from .0550 to .0381. Fitted distances averaged .0329 for truth .01 and .0667 for truth .12. The grid ends at .08. Power at 12 sites, overlap after loss and extrapolation beyond the grid remain concerns.

### Paired changes from base

Entries are per-observation changes with paired 95% percentile intervals. Lower is better except for recall. The two X contrasts each average two observations per background. Each Brier score averages four. Intervals touching zero fail the strict gate.

| Arm | False X on X0 | Exact recall on X1 | X Brier | C Brier |
|---|---:|---:|---:|---:|
| x_only | −.0078 [−.0234, 0] | −.0078 [−.0234, 0] | +.00038 [−.00751, .00829] | −.000014 [−.000041, 0] |
| c_only | −.0078 [−.0234, 0] | 0 [0, 0] | −.00389 [−.01168, 0] | +.02786 [.01297, .04251] |
| both | −.0156 [−.0391, 0] | −.0078 [−.0234, 0] | −.00350 [−.01520, .00815] | +.02782 [.01294, .04247] |

For both, the false-X improvement came from two backgrounds, with 62 ties. The exact recall loss came from one background, with 63 ties. The mean unrooted / rooted RF changes were 0 [−.0234, .0234] and +.0156 [−.0156, .0469]. C recall changed by +.0313 [−.0156, .0781] with three backgrounds higher, one lower and 60 tied. The point safeguards also failed. X fitting hurt pooled rooted RF and X event and position scores. C fitting hurt site precision overall, on far tracts and with losses. The short-background point safeguards held in all arms. These small differences do not establish equivalence or warrant promotion.

## What changed from the earlier controls

In the [original factorial](xc-factorial-20261223.md), including conversion improved exact X recovery from 65 to 110 of 128 joint positives. Those searches inherited the simulated lengths and started one move from truth. This experiment asks a different question. **Every arm includes conversion** and uses trees estimated from the observed alignment. Only the cross-family weights change. There is no change to native behavior.

### Independent backgrounds and matched observations

The seed was 2026122351. Two separate training panels each use 64 independent backgrounds, one observation per background, 16 in each planted X,C cell. A third set of 64 backgrounds supplies all four paired observations per background. No trained weights or thresholds are updated on test data. Within each partition we cross four binary factors, giving four backgrounds per combination. Training uses each planted cell once per combination.

* One duplication above the root of `((((A,B),D),E),F);` produces two copies. Either retain all ten tips or lose A or B in one copy and D in the other. Suppress unary nodes in tree truth. Shuffle the surviving labels independently of copy identity.
* At X=0 the pre-copy genealogy G equals the surviving tree H. At X=1 apply one [§6.2 X1 block](../../AIOI_SPEC.md) at a random copy root. Its one internal child and the root of that copy are consumed once. Choose one of the two alternative joins uniformly and preserve the three boundary subtrees. Losses are below these joins. This conditional design fixes the event count and location class. It has no true population η or true transfers.
* Generate 384 JC columns per family, sharing edge uniforms across X states. Draw lengths independently in the recorded ranges, including 0.005–0.04 for the inner edges used by X. For C=1 copy one uniformly placed interior interval with random direction. Lengths are 12 or 24 (short) and 96 or 144 (long). Distances are 0.01 (near) or 0.12 (far, outside the fitted grid). C=0 keeps the same background DNA.
* Terminal copying uses a surviving same-species pair. Ancestral copying starts from the realized donor AB stem midpoint, traverses the residual distance and half the recipient stem, then reuses descendant innovations. This precedes loss. One AB edge has a single surviving tip in the loss stratum, so the midpoint along the collapsed edge used in fitting can differ from the generating location.

### Common finite set and normalized likelihoods

For each observation independently, the [driver](../../benchmarks/generax/xc_calibrate.py) receives DNA and the ordinary gene-to-species map at its estimation boundary. It uses the species tree, fixed D/T/L propensities 0.1/0.01/0.03 and JC. Neither the ID, planted states, H, G, simulated lengths, tract, nor resource measurements enter selection. A sequence-only JC neighbor-joining start with constant seed 491 feeds ordinary native NNI with all-root search and branch fitting. Then recurrent rooted NNI uses fixed lengths, η=0.2, mean length 100, distance 0.01 and guide off. All arms rescore that endpoint and every rooted NNI neighbor with the same fitted edge lengths (13 or 17 distinct trees including the endpoint). This proposal favors the baseline. No method gets its own restart.

For candidate t and η component e let R(t,e) denote the native summed DTLX reconciliation likelihood with at-least-one ascertainment already included. We use **q(t|e) = R(t,e) / Σᵤ R(u,e)** over the observed set, separately for every e. This local conditioning removes component-dependent candidate mass. It is a study approximation. It does not change native ascertainment or justify conditioning general DTL on fixed copy counts.

Let J(t) be the JC likelihood and z(t,k) the native log ratio from the [recurrent forward sum](recurrent-conversion-20261223.md) at tract setting k. Freeze [expanded ancestral eligibility](conversion-extensions-20261223.md) from a representative history at η=0.2 for every candidate in all arms. Every observation has terminal opportunities. The native prior assigns exactly half the mass to the empty path. The no-tract component is L(t,0) = J(t). The positive component is **L(t,k) = J(t) × (2 exp(z(t,k)) − 1)**, subtracting the empty path and dividing by the positive-path prior mass. The equal mixture of L(t,0) and L(t,1) restores the native default. We compute in logs and check the native no-C probability against 0.5 exp(−z).

For X training, each family's likelihood vector is Σₜ q(t|e) Σₖ bₖ L(t,k) with b fixed at the default. For C training it is Σₜ q(t|0.2) L(t,k). Fit each vector collection separately with [MAP EM](../../benchmarks/generax/x1_fit_prior.py), Dirichlet parameters 1 + 4 times the prior center. The centers are uniform over η and half no-C plus equal remaining mass over four positive settings. This uses training likelihoods alone. Since proposals and fitted lengths depend on the alignment, the scores are plug-in estimates on an observed set. They do not integrate tree search, branch uncertainty or eligibility histories.

For weights a,b choose the first maximum of (Σₑ aₑ q(t|e)) (Σₖ bₖ L(t,k)). On that tree update a by q and b by L and normalize each. Report conditional occurrence probabilities. For X the no-block probability at e is R(t,0)(1−e)ᵐ / R(t,e), where m counts parents with at least one internal child. With no rotation H must equal t and all eligible parents skip. Average over updated a. Decode representative Viterbi X blocks at the resulting mean η. **η=0 retains transfer.** For C, subtract the updated empty weight from one. At probability ≥0.5 use the native MAP path of the modal positive setting, which can still be empty. Report mean duration and distance conditional on positive paths. Neither plug-in decoder is a marginal event estimator.

### Scoring and gates

The CSV uses `group=all` for the 16 primary rows and rounds means and ratios to five decimal places. Gates use unrounded values. Retention and loss split every cell. Length, distance and scope each partition the C-positive cells separately. Overlapping groups must not be added. RF and rooted RF are mean raw symmetric differences to G, before copying. `px`, `pc` and `eta` are family means. `xb` and `cb` are mean squared errors of any-event probabilities against the planted indicators (Brier scores). `added` counts selected trees with at least one extra directed opportunity anywhere. It does not identify the true pair.

* X position (`pos`) requires the exact parent tip union. Exact X additionally requires the latent joined pair, observed joined pair and remaining observable sister. Multiplicity counts and only one event can match.
* A C event requires exact scope, directed donor and recipient sets and inclusive interval IoU ≥0.5. Mean IoU includes zeros for misses without correctly directed overlap. Site counts credit any correctly directed, scope-matched intersecting columns, even below the event cutoff. All other predicted columns count as false positives. `x_any` and `c_any` count families with calls.
* Precision and recall use pooled counts, TP divided by calls and TP divided by planted totals respectively. Undefined ratios are NA. A null false-block rate counts all X calls per X-null family and can exceed one. It differs from the fraction of families calling X.

Compare each alternative to base using 10,000 paired bootstrap draws of backgrounds within the 16 design strata, keeping all four cells together and training fixed. Require descriptive 95% percentile intervals strictly favoring lower X-null false blocks per family, higher X-positive exact recall and lower X and C Brier scores. Also require no point deterioration in either RF or any position, event or site precision and recall pooled and on short, far and loss backgrounds, including their paired controls. Complete execution and exact repeat agreement are prerequisites. These screens omit training uncertainty and multiplicity adjustment. Four independent units per stratum limit inference.

## Execution and validation

On 23 December 2026, the full panel took **528.13 s** including generation, native calls, fitting, scoring and logging. The driver used Python 3.12.16 with NumPy 2.3.5 on macOS 27.0.1 arm64. The installed binary used adaptive CPU double with BEAGLE 4.1.0 CPU verification. The driver peak RSS was 52.02 MiB. Native peaks are per process, measured separately. Preliminary checks on an independent stream warmed up the CLI before measurement.

| Partition | Inputs | Candidate trees | Native calls | Evaluations | Sum of process wall s | Peak native MiB |
|---|---:|---:|---:|---:|---:|---:|
| X training | 64 | 960 | 6,848 | 458,551 | 86.08 | 6.95 |
| C training | 64 | 960 | 6,848 | 461,368 | 69.83 | 6.92 |
| Test | 256 | 3,840 | 28,416 | 1,833,111 | 311.16 | 6.92 |

The process timer includes startup and capture. Counts use native search evaluations plus one per fixed-tree invocation. Each input shares two searches and seven evaluations per candidate across all arms. Each held-out arm adds one traceback. Median traceback wall ms / peak native MiB over 256 calls were 8.66 / 5.13 (base), 8.65 / 5.14 (x_only), 8.51 / 5.16 (c_only) and 9.18 / 5.16 (both). The last median was about 6% higher than base. These are incremental costs. No independent end-to-end arm timing or speed claim is supported. The measurement is sensitive to host load, fixed execution order and short process startup. Compact checks also ran during the study.

All **42,112/42,112** native calls succeeded, producing **1,024/1,024** test predictions. Each of the 384 ordinary and 384 recurrent searches stopped normally at `no-improving-tested-move` and `no-improving-conversion-nni` respectively. Both used one thread, ceilings of 100 rounds and 100,000 evaluations per search and a 60 s external timeout per invocation. Maximum rounds were 5 in each search, maximum evaluations 16,044 and 161 respectively. Equal limits do not imply equal work. Failures, partial results, timeouts and missing rows were all zero.

A fresh process regenerated both training panels and repeated all four cells of held-out backgrounds 0, 7, 10 and 13. Both fitted weight vectors, all 128 training records and 16 test records (64 predictions) agreed exactly after excluding wall time and RSS. This includes candidate table hashes, scores in the training vectors, stops, evaluation counts, trees, calls and metrics. The repeat added no independent observations. All 15,472/15,472 calls succeeded with 1,042,081 evaluations, zero missing, partial, failed or timed-out results, 182.77 s wall and 51.77 / 6.97 MiB peak driver / native RSS. Retained temporary results and audit logs totaled under 4 MiB. The main run used 2,753,030 evaluations.

The baseline selected the independently rescored native endpoint in 256/256 observations. A separate check reconstructed every winning tree from the endpoint and independently recounted directed site sets, interval hits, exact X matches and both RF distances. Background 35 produced identical observations across X states at each C level. All corresponding estimates agreed despite different truths. We kept both pairs. There were 382 distinct DNA and mapping combinations across 384 inputs, with no cross-partition repeats.

Ten compact checks passed, including direct JC pruning on 30 candidates, the three-tip X1 kernel, η=0 versus native DTL, inheritance through loss, no callable overlap, regularization and rejection of incorrect scores, profiles, binaries and malformed logs. The existing eight factorial tests, six event tests and tree self-test passed. The experiment used the installed executable throughout. No new binary, native changes or five-method refresh were involved.

### What remains open

This study has one duplication shape, no true transfers, a balanced event prevalence and at most one real tract. It cannot establish performance on empirical families, recurrent or overlapping tracts, or other copy histories. For the next experiment, separate proposal and scoring data and vary event prevalence on fresh families to test whether null overprediction persists. The current test set should stay out of future tuning.

## Reproduction

The full study and repeat require fresh output directories. Set `PYTHON` to the supplied NumPy Python and `AIOI` to the installed binary. Use the provided project copy with its unchanged local helpers. The [test and audit script](../../benchmarks/generax/xc_calibrate_tests.py) accepts just `--aioi PATH` for compact controls. With `--audit` it also verifies manifests, full input inventories, training vectors and replay, prints resources and paired results, and exclusively creates the CSV.

```sh
b=benchmarks/generax
work=$(mktemp -d)
"$PYTHON" -B "$b/xc_calibrate_tests.py" --aioi "$AIOI"
"$PYTHON" -B "$b/xc_calibrate.py" --aioi "$AIOI" --directory "$work/full"
"$PYTHON" -B "$b/xc_calibrate.py" --aioi "$AIOI" --directory "$work/repeat" --repeat
"$PYTHON" -B "$b/xc_calibrate_tests.py" --aioi "$AIOI" \
  --audit "$work/full" "$work/repeat" "$work/xc-calibration-20261223.csv"
"$PYTHON" -B "$b/xc_factorial_tests.py" --aioi "$AIOI"
"$PYTHON" -B "$b/event_accuracy_tests.py"
"$PYTHON" -B "$b/trees.py"
```

The supplied aioi 0.1.59-dev executable reports an unversioned commit. Its required SHA-256 is `ff7735624c6c412325cb7a3826aecce7c9cdf1dd7f45942a2cba5e7ef16c5656`. The design SHA-256 is `8d94c9e66243ea5f41589f068d6a08574671e92b907ca849a71ea46742e6310f`. The driver SHA-256 is `b2115705415d9862e850a3fb86e71904afdabf39b161c1384231faeadf1f8872`. Temporary logs contain per-observation input and candidate table hashes, training evidence or held-out truth and predictions, stop reasons, process costs and evaluation counts. The manifest records fitted weights, environment, wall time, driver peak RSS and checksums. Failed or partial execution stops the run without a complete manifest.

The measured driver had SHA-256 `497eaf6ad01a33611c6e5c07d657a980dc12b11a3510057c3c90c946d2fa967a`. The only later change renamed the local Newick string in `neighbors` to `subtree`. The design and CSV are unchanged. A fresh `--repeat` refit both panels (15,472/15,472 calls, 121.14 s, 52.06/6.94 MiB peak Python/native RSS). With those weights the measured driver replayed all 16 subset inputs (1,776/1,776 calls, 13.93 s, 62.70/6.77 MiB including the audit). All 64 predictions and candidate hashes matched exactly apart from time and RSS.
