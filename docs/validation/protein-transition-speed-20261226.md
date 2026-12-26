# Protein transition accuracy and cost on Mosaic and Skew

26 December 2026 JST · aioi 0.1.63-dev · supplied snapshot `b7f20c6e` · [standalone candidate](../../benchmarks/streamed_spr/protein_transition_speed.patch)

**Both 10,000-tip LG+R4 fits pass the original 10⁻⁷ nat limit.** The
largest absolute discrepancy against independent uniformization fell
from 1.531 × 10⁻⁶ to 9.313 × 10⁻⁹.
On this Apple arm64 host, the candidate used 47.4% less CPU than
the corrected control in the public matrix loop and 77.1% less with one rare
site at the end of a branch trial. Regular and all-rare branch trials
cost slightly more CPU. The local searches establish equivalent
results to the corrected control at the tested cap. Whole-search speed on Linux is open.
This is an experimental patch. The production tree remains unchanged.

M1/M4/M6 · [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 ·
RQ-08–12 and 16–18. The DTLX checks also exercise RQ-04–06.
J adds the sequence log likelihood and log summed reconciliation
likelihood. The parameter prior is zero. Higher J is better within a case.

## What changed

* **A** is the clean supplied source, including the ordered FreeRate sweeps
  of `1b476938`. **S** ports [the stability trial](lg-matrix-stability-20261226.md)
  to A, including centering the new fit projection. It retains the old
  packet restarts. **C** is the complete candidate applied directly to A.
  The patch changes only `src/sequence/likelihood.cpp` and
  `tests/unit/aa_tests.cpp`. Apply it once without the earlier patch.
* The error is visible in rare off-diagonal entries such as C→E. In
  the original spectral sum, order-one terms cancel to recover a very
  small probability. Taking its log magnifies the relative error.
  For a 20-state generator Q, effective distance t and x = tλ, S and C
  restore tQ directly and add I last. The reversible transform uses only
  `expm1(x) - x` when t max(−λ) ≤ 1. Larger arguments use `exp(x)`.
  LG and WAG share this calculation. Exact zero, guarded uniformization
  through 10⁻⁸, invalid length handling and the −10⁻¹² negative-entry
  check remain. There is no new probability clamp or row normalization.
* C shares the ordered projection across public transitions, the native
  cache, matrix batches, BEAGLE uploads and fit sweeps. Public calls
  transpose locally. Cache owners can supply columns and frequency
  factors. The old frontier-only LG fill is gone. Protein matrices can use
  the fast projection without a forest cut. The fit planner, zero-rate
  shortcut, ordered DNA kernel, codon matrices, medium BEAGLE buffering
  and SPR routines are unchanged.
* On the ordered Apple arm64 AppleClang 21 Release build, two source rows
  share columns. The first 16 products round before addition and the last
  four use fused multiply-add. The ordered GNU 13 Linux x86-64 build
  requires the existing AVX20 and Release flag gates, ordered SSE2
  math without a global FMA target, and runtime AVX and AVX-512F
  for four-row projection. That path also uses four rows for
  (rQ)P and (rQ)²P. Other builds retain a four-destination protein
  reduction and ordered derivative products across contiguous columns.
  All reductions visit source states in order.
* Packed branch trials have separate dispatch. For proteins they
  require LG+R4, four positive rates and weights, prepared site arrays,
  scratch space, the normal floating-point environment and 512–2,048
  patterns in multiples of eight. The packed kernel is built for
  ordered Apple arm64 or the GNU 13 Linux x86-64 AVX row build. The
  latter additionally requires the LG packet flag, AVX and AVX-512F
  at runtime. Other branch routes retain their own eligibility tests.
* Signed edge coefficients can still cancel. S and C retain the 10⁻⁹
  category check and use the same additional retry threshold K × 2⁻¹⁸
  for a K-category site after factoring out its largest log scale.
  The threshold is a heuristic for lost precision. It never replaces a
  probability. Uncached evaluation tests in log space. Identity products
  already evaluated at length zero need no mixture retry.
* A category failure still leaves the packet path. When just the
  **mixture** is small, C recomputes that site from nonnegative
  transition products in the four-category packet kernels, including
  packed branch trials. Derivatives contract the two generator products.
  At the first suspect lane the packed trial switches to a kernel
  that can retry sites. It recomputes the current eight-site packet
  and resumes summation at that lane.
  Each earlier site is counted once. Regular trials avoid matrix
  ownership and individual lane writes. On the first retry C shares
  one transpose and one set of factors across four categories. The
  per-trial allocation is 12,800 bytes for values or 38,400 with
  derivatives. A memory budget or allocation failure declines this fast
  path. The scalar path also retries suspect sites. Existing tiny and
  impossible likelihood handling remains in force. No change to charges,
  deadline polls, cache keys, proposal checks or incumbent verification.

## Why target branch trials

The supplied `num26-summary.json` (SHA-256
`1ef6d4ffa9179d438f03217987cff23b16c85b1ecfed39e3c229872b496e9187`)
reports historical 0.1.62-dev sources, base `f7490b23`, build 137320833.
These are the old plain / stability arms on GCC 13 Xeon 6966P-C, eight
bound physical cores. Each row has one measured pair after one warm
pair. All 16 processes returned feasible exit 6 at the stated cap.
Times are seconds. Phase walls are inclusive and can overlap.

| Input / charges | Process wall | CPU | Fit | Branch optimization | Edge value | Edge derivatives |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic 655,360 | 163.45 / 205.35 | 701.71 / 764.26 | 75.18 / 93.27 | 59.59 / 82.64 | 8.76 / 11.63 | 6.60 / 14.17 |
| Skew 655,360 | 161.54 / 180.83 | 732.40 / 763.70 | 76.17 / 84.18 | 59.97 / 70.84 | 8.85 / 11.81 | 6.89 / 14.19 |
| Mosaic 2,400,000 | 461.96 / 504.59 | 1654.89 / 1777.04 | 154.56 / 165.67 | 173.80 / 205.45 | 28.29 / 38.66 | 17.23 / 30.91 |
| Skew 2,400,000 | 407.36 / 419.82 | 1702.38 / 1776.57 | 119.59 / 119.18 | 163.97 / 177.47 | 27.47 / 39.14 | 17.24 / 30.89 |

Derivative time rose in every pair. Fit time varied. At the deeper
cap SPR midpoint times were 43.55 / 43.25 and 41.86 / 40.38 s.
The old retry could discard an almost finished packed trial, then repeat
the work in another kernel and compute two dense derivative matrices per
category. The phase data motivated the isolated tests below. They cannot
attribute every process difference to this mechanism. At 655,360, ΔJ
was +11.480 and −9.668. At 2.4 million, |ΔJ| was below 0.001.
Raw unrooted RF to truth stayed at 600 and 626 for the short pairs,
576 and 610 for the longer pairs. Branch updates differed. These data
supply no timings for the present candidate.

## Independent fixed-tree checks

Each gappy family has 1,000 species and 768 distinct site patterns.
The [unchanged probe](../../benchmarks/cpu_budget_r4/model_fit_probe.cpp)
requested eight workers and pattern classes. All arms used both, returned
0 with **incomplete** 18/18 fits and passed their own fresh BEAGLE
check. BEAGLE shares the production matrices. The checks below use
each arm's own fitted Q, frequencies, category rates and weights.
Differences are independent score minus fit in nats.

| Input | Arm | Fit | Uniformization | Centered NumPy eigensystem | Public matrices |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | A | −5356821.611314591 | −1.5311e−6 | −1.5395e−6 | 0 |
| Mosaic | S, C | −5356821.611313473 | +9.3132e−9 | +1.8626e−9 | +1.0245e−8 |
| Skew | A | −5274510.506159201 | −1.2051e−6 | −1.2126e−6 | +4.6566e−9 |
| Skew | S, C | −5274510.506160405 | −9.3132e−10 | −8.3819e−9 | −9.3132e−10 |

S and C matched in every non-timing probe field and every public matrix
byte for 43,186 and 57,684 distinct real edge times, plus an unused
zero root identity on Skew. Holding A's parameters fixed, C's public matrices gave
the same two logs as uniformization to the recorded 17 digits.
The fitted Mosaic parameters moved slightly. The Skew rates and weights
stayed fixed.

In a second check, S and C also agreed on every non-timing field
after 24 of 24 charges, again incomplete. The scores were
−5356814.486007738 and −5268623.313784810. Uniformization differed
by +9.313 × 10⁻¹⁰ in each case. The eigensystem differences were
−7.451 × 10⁻⁹ and −6.519 × 10⁻⁹. The fresh BEAGLE discrepancies
were at most 1.863 × 10⁻⁹.

Reproduce [the independent pruning](weekend-first-20261226.md#freerate-fit-limits)
on all original columns. Treat gaps as all residues, normalize each
internal conditional vector by its maximum, retain impossible zeros
and use compensated sums for log scales. Mix categories in log space
and use `math.fsum` across sites. For μ = max(−Qᵢᵢ), form powers of
I + Q/μ and Poisson weights through order 24. Both 18-charge fits
have μt < 1. For longer returned edges halve t until μt ≤ 1 and square
back. Independently apply NumPy `eigh` to √D Q √D⁻¹, D = diag(π),
transform `expm1(tλ)` back and add I. Public-matrix checks use the same
pruning loop with sorted distinct binary64 times. Exact root identity
avoids a spurious root branch.

<details>
<summary>Repeat the two independent checks at 18 evaluations</summary>

Save the Python block as `rescore.py` in TMP. With the builds below,
choose arm A, S or C. DATA points at the extracted folders. The script
is specific to these two binary trees, one-line sequences and μt < 1.
It checks both cases before returning a failure. It exited 1 for A
and 0 for S and C. No transition code from aioi is used in pruning.

```sh
for case in mosaic-aa skew-aa
do
  "$TMP/build-$arm/fit" "$DATA/$case/alignment.fa" "$DATA/$case/start.nwk" aa 18 8 classes > "$TMP/$arm-$case.json"
done
"$PY" "$TMP/rescore.py" "$DATA" "$TMP/$arm-mosaic-aa.json" "$TMP/$arm-skew-aa.json"
```

```python
import json, math, pathlib, re, sys
import numpy as np

def check(directory, fit):
    lines = (directory / 'alignment.fa').read_text().splitlines()
    index = {s[1:]: i for i, s in enumerate(lines[::2])}
    alphabet = np.full(256, 255, dtype=np.uint8)
    alphabet[list(b'ARNDCQEGHILKMFPSTWYV-')] = np.arange(21)
    tips = alphabet[np.frombuffer(''.join(lines[1::2]).encode(), np.uint8)].reshape(10000, 768)
    assert tips.max() == 20 and len(np.unique(tips.T, axis=0)) == 768
    tree = (directory / 'start.nwk').read_text().strip().replace("'", "")
    tokens = re.findall(r'g\d+|:[0-9.eE+-]+|[(),;]', tree)
    assert ''.join(tokens) == tree
    postorder, edges = [], []
    for token in tokens:
        if token.startswith('g'):
            postorder.append(index[token])
        elif token == ')':
            postorder.append(None)
        elif token.startswith(':'):
            edges.append(float(token[1:]))
    assert len(edges) == 19998 and len(postorder) == 19999
    assert len({i for i in postorder if i is not None}) == 10000
    times, ids = np.unique(np.array(edges + [0.])[:, None] * fit['rates'], return_inverse=True)
    ids = ids.reshape(-1, 4)
    q = np.array(fit['Q']).reshape(20, 20)
    freq = np.array(fit['frequencies'])
    eye = np.eye(20)
    def prune(m):
        assert np.array_equal(m[0], eye) and m.min() >= 0
        assert np.max(abs(m.sum(axis=2) - 1.)) < 1e-13
        cats = []
        for c, weight in enumerate(fit['weights']):
            stack, scale, comp = [], np.zeros(768), np.zeros(768)
            for leaf, k in zip(postorder, ids[:, c], strict=True):
                if leaf is not None:
                    table = np.vstack((m[k].T, m[k].sum(axis=1)))
                    stack.append(table[tips[leaf]])
                    continue
                right = stack.pop()
                a = stack.pop()
                a *= right
                peak = a.max(axis=1)
                peak[peak == 0] = 1.
                y = np.log(peak) - comp
                new = scale + y
                comp = (new - scale) - y
                scale = new
                a /= peak[:, None]
                stack.append(a @ m[k].T)
            assert len(stack) == 1
            with np.errstate(divide='ignore'):
                cats.append(math.log(weight) + np.log(stack[0] @ freq) + scale)
        sites = np.logaddexp.reduce(np.stack(cats), axis=0)
        assert np.isfinite(sites).all()
        return math.fsum(sites) - fit['score']
    mu = max(-q.diagonal())
    u, r = times * mu, eye + q / mu
    assert max(u) < 1 and r.min() >= 0
    powers, coeff = [eye], [np.exp(-u)]
    for k in range(1, 25):
        powers.append(powers[-1] @ r)
        coeff.append(coeff[-1] * u / k)
    uniform = prune((np.array(coeff).T @ np.array(powers).reshape(25, 400)).reshape(-1, 20, 20))
    root = np.sqrt(freq)
    lam, v = np.linalg.eigh((q * root[:, None]) / root[None, :])
    eigen = prune(eye + ((v * np.expm1(times[:, None, None] * lam)) @ v.T) * (root[None, :] / root[:, None]))
    print(directory.name, uniform, eigen, flush=True)
    return max(abs(uniform), abs(eigen)) <= 1e-7

data = pathlib.Path(sys.argv[1])
results = [check(data / case, json.loads(pathlib.Path(path).read_text()))
           for case, path in zip(('mosaic-aa', 'skew-aa'), sys.argv[2:], strict=True)]
sys.exit(0 if all(results) else 1)
```

</details>

## Local timing

Darwin 27.3.0 arm64, AppleClang 21.0.0, CMake and CTest 3.31.8,
C++20 Release, CPU BEAGLE 4.1.0 at
`615c85312953c7febffc0d79b213d060e5302412`. The CPU double-precision
adapter uses manual log scaling and no BEAGLE threads. Its API flags
and MIT license were checked. The license matched the vendored copy.
Development checks used Python 3.12.16 and NumPy 2.5.4.

Process wall is monotonic time through exit. CPU adds user and system
seconds from Darwin `wait4`. Peak is maximum measured RSS in MiB.
C was built from the same source bytes checked by fresh patch application.
The repeated timing series ran sequentially without overlapping builds
or other benchmark processes from this task. The machine was shared and unpinned.

Values are A / S / C medians over three fresh processes after one
warm-up per arm. Peak uses the maximum of the three. In each set
the orders were (ASC) CSA SAC ACS, reversed for Skew fits and one
rare site. Positive savings mean lower cost, computed separately for
wall and CPU as 100 × (1 − median of within-set C/S). Wins count
lower C times out of three. No outliers were removed.

| Process | Wall s | CPU s | Peak MiB | Saved wall / CPU | Wins wall / CPU |
| --- | ---: | ---: | ---: | ---: | ---: |
| Public matrices | 6.445 / 3.883 / 1.845 | 4.132 / 3.138 / 1.636 | 3.61 / 3.62 / 3.59 | +46.3% / +47.4% | 3 / 3 |
| Regular | 0.254 / 0.289 / 0.304 | 0.250 / 0.264 / 0.284 | 5.08 / 5.09 / 5.11 | +9.9% / −2.4% | 2 / 1 |
| One rare | 0.255 / 2.265 / 0.459 | 0.245 / 1.767 / 0.417 | 5.09 / 5.25 / 5.30 | +79.0% / +77.1% | 3 / 3 |
| All rare | 0.040 / 4.092 / 4.196 | 0.038 / 2.891 / 2.891 | 4.70 / 4.83 / 4.83 | −9.3% / −0.5% | 1 / 0 |
| Mosaic fit process | 15.294 / 15.558 / 11.317 | 15.982 / 16.174 / 15.869 | 10,608.64 / 10,609.41 / 10,614.98 | +9.1% / +2.8% | 3 / 3 |
| Skew fit process | 14.360 / 10.537 / 16.957 | 16.515 / 16.459 / 16.396 | 10,608.83 / 10,609.62 / 10,607.64 | −24.9% / +0.4% | 1 / 2 |

The transition loop uses A's fixed 18-charge rates on both inputs.
Each process evaluated the same 100,870 sorted effective times in
case order 12 times. In a separate single pass, all 322,784,000
bytes of matrix output matched between S and C.
The branch probe uses the production
`BranchTrials` on 768 uncompressed C/C or C/E observations against
an identity sister. One rare site is placed last to expose restart
cost. Each length uses four positive default LG+R4 categories. There
are 8,192 evaluations and 8,192 derivative calls per process for the
all-regular and last-rare rows, 1,024 of each for all-rare.
These fixtures isolate the retry paths. Their frequencies do not
estimate the frequency of rare events in a search. A's rare scores
fail the independent check. The cost comparison is S against C.
The 48 isolated runs and 24 fits all returned 0 with empty stderr.
C matched S on every branch score and derivative digest, including
both rare cases. Regular results also matched A. Each repeated fit
matched its own initial result in every non-timing field.

For the phases below, branch values and derivatives are separately
timed loops inside the same process. The fit rows cover `fit_sequence`
alone. The whole fit process also reads the alignment, sets up the
engine and checks the returned fit with fresh BEAGLE.

| Phase | Wall s | CPU s | Saved wall / CPU | Wins wall / CPU |
| --- | ---: | ---: | ---: | ---: |
| Regular value | 0.092 / 0.095 / 0.095 | 0.090 / 0.094 / 0.093 | −0.0% / +0.9% | 1 / 2 |
| Regular derivatives | 0.154 / 0.182 / 0.174 | 0.153 / 0.167 / 0.168 | +12.2% / −0.8% | 2 / 1 |
| One rare value | 0.089 / 0.550 / 0.145 | 0.083 / 0.455 / 0.140 | +72.9% / +69.4% | 3 / 3 |
| One rare derivatives | 0.151 / 1.729 / 0.300 | 0.148 / 1.323 / 0.271 | +81.5% / +79.7% | 3 / 3 |
| All rare value | 0.013 / 1.418 / 1.882 | 0.013 / 1.192 / 1.290 | −32.7% / −13.0% | 0 / 0 |
| All rare derivatives | 0.019 / 2.667 / 2.116 | 0.019 / 1.692 / 1.597 | +3.4% / +5.6% | 3 / 3 |
| Mosaic fit | 4.393 / 4.137 / 3.783 | 10.332 / 10.742 / 10.737 | +20.0% / +0.7% | 3 / 2 |
| Skew fit | 2.716 / 2.636 / 4.385 | 10.376 / 10.604 / 10.616 | −46.0% / −0.1% | 1 / 1 |

**Where the change paid off.** The public matrix and last-rare
loops used less wall and CPU time in all three measured sets.
For one rare site the median paired CPU saving was 69.4% for values
and 79.7% for derivatives. The first 767 sites keep their sums and
only the last packet is replayed. This case isolates the cost of
restarting a nearly complete trial.

**Where it did not.** Regular process CPU rose 2.4% with mixed signs
across sets. All-rare process CPU rose 0.5%. Its value loop cost
13.0% more CPU in the median pair. With a retry at every site C
keeps computing packet sums for the entire trial before replacing
each site, whereas S leaves the packet loop immediately. All-rare
derivatives saved 5.6% CPU. The original numerical error prevents
treating A's very short rare-site times as an equivalent result.

**Fit costs remained close in CPU time.** The 18-charge fit phase
saved 0.7% CPU on Mosaic and cost 0.1% more on Skew. These fits
already had ordered matrix sweeps in S. The public matrix loop
isolates a separate entry point. The whole probe used 2.8% and
0.4% less CPU by paired median. Wall fell 9.1% on Mosaic and rose
24.9% on Skew, with Skew pair savings ranging from −74.8% to +10.1%.
Variable wall at similar CPU and identical work limits the conclusion
to the observed component savings. Peak RSS on these fits changed
by less than 6 MiB against S. Repeat the matched searches on the
intended Linux host before deciding on adoption.

<details>
<summary>Individual process savings in measurement order</summary>

Values are percentages for C relative to S. Reversals between sets
make the shared-host wall and fit results particularly uncertain.

| Process | Wall by set | CPU by set |
| --- | ---: | ---: |
| Public matrices | +56.1 / +46.3 / +42.2 | +47.4 / +48.9 / +47.3 |
| Regular | −16.6 / +9.9 / +18.7 | −12.0 / +3.9 / −2.4 |
| One rare | +79.0 / +78.1 / +85.4 | +75.2 / +77.1 / +78.2 |
| All rare | −9.3 / −10.0 / +14.8 | −5.4 / −0.0 / −0.5 |
| Mosaic fit process | +9.1 / +6.5 / +32.8 | +0.0 / +2.8 / +4.6 |
| Skew fit process | −24.9 / +10.1 / −74.8 | +3.2 / +0.4 / −2.0 |

Each observation gives wall s / CPU s / peak MiB. Warm-up processes
are shown here and excluded from medians and maxima.

| Process | Set | A | S | C |
| --- | ---: | ---: | ---: | ---: |
| Public matrices | Warm | 3.955 / 3.894 / 3.61 | 3.529 / 3.229 / 3.59 | 1.857 / 1.679 / 3.58 |
| Public matrices | 1 | 4.298 / 3.807 / 3.61 | 3.883 / 3.112 / 3.62 | 1.706 / 1.636 / 3.59 |
| Public matrices | 2 | 6.768 / 4.149 / 3.59 | 3.434 / 3.138 / 3.58 | 1.845 / 1.604 / 3.59 |
| Public matrices | 3 | 6.445 / 4.132 / 3.61 | 4.537 / 3.271 / 3.58 | 2.620 / 1.724 / 3.59 |
| Regular | Warm | 0.323 / 0.295 / 5.06 | 0.307 / 0.268 / 5.05 | 0.270 / 0.258 / 5.08 |
| Regular | 1 | 0.254 / 0.246 / 5.06 | 0.271 / 0.264 / 5.06 | 0.316 / 0.295 / 5.11 |
| Regular | 2 | 0.258 / 0.254 / 5.06 | 0.289 / 0.264 / 5.05 | 0.261 / 0.254 / 5.11 |
| Regular | 3 | 0.253 / 0.250 / 5.08 | 0.374 / 0.277 / 5.09 | 0.304 / 0.284 / 5.11 |
| One rare | Warm | 0.381 / 0.252 / 5.06 | 3.134 / 1.742 / 5.23 | 0.715 / 0.439 / 5.23 |
| One rare | 1 | 0.261 / 0.248 / 5.06 | 2.179 / 1.741 / 5.25 | 0.459 / 0.432 / 5.28 |
| One rare | 2 | 0.255 / 0.245 / 5.09 | 2.265 / 1.819 / 5.25 | 0.496 / 0.417 / 5.25 |
| One rare | 3 | 0.248 / 0.236 / 5.09 | 3.038 / 1.767 / 5.23 | 0.443 / 0.386 / 5.30 |
| All rare | Warm | 0.054 / 0.039 / 4.64 | 4.522 / 2.956 / 4.81 | 4.725 / 2.997 / 4.78 |
| All rare | 1 | 0.045 / 0.041 / 4.70 | 2.742 / 2.696 / 4.78 | 2.997 / 2.841 / 4.80 |
| All rare | 2 | 0.038 / 0.033 / 4.66 | 4.092 / 2.891 / 4.81 | 4.502 / 2.891 / 4.83 |
| All rare | 3 | 0.040 / 0.038 / 4.64 | 4.925 / 2.964 / 4.83 | 4.196 / 2.978 / 4.83 |
| Mosaic fit process | Warm | 9.783 / 16.099 / 10,546.59 | 8.998 / 16.207 / 10,607.34 | 9.439 / 16.157 / 10,606.94 |
| Mosaic fit process | 1 | 11.716 / 15.463 / 10,608.64 | 12.447 / 16.076 / 10,608.52 | 11.317 / 16.072 / 10,548.20 |
| Mosaic fit process | 2 | 18.502 / 16.734 / 10,606.16 | 15.992 / 16.174 / 10,609.41 | 14.949 / 15.719 / 10,548.19 |
| Mosaic fit process | 3 | 15.294 / 15.982 / 10,547.58 | 15.558 / 16.627 / 10,606.14 | 10.448 / 15.869 / 10,614.98 |
| Skew fit process | Warm | 10.011 / 16.824 / 10,546.78 | 10.142 / 16.786 / 10,547.22 | 9.515 / 16.776 / 10,552.48 |
| Skew fit process | 1 | 10.975 / 16.515 / 10,605.97 | 9.911 / 16.899 / 10,608.00 | 12.379 / 16.365 / 10,555.81 |
| Skew fit process | 2 | 14.360 / 16.005 / 10,608.83 | 18.856 / 16.459 / 10,606.19 | 16.957 / 16.396 / 10,607.64 |
| Skew fit process | 3 | 19.672 / 17.202 / 10,607.70 | 10.537 / 16.189 / 10,609.62 | 18.416 / 16.514 / 10,546.77 |

</details>

**Why resume within a packet.** The first layered trial wrote corrected
lanes inside every packet reduction. In a separate warm-up plus three
measured sets, CPU relative to S fell 73.5% with one rare site, but
rose 21.8% with none and 0.3% with all rare. Keeping the ordinary
loop separate avoids forcing every packet through code that can
modify individual vector lanes. Two scratch variants tested a packet
mask and scalar copies before the final resume design. The first trial's
24 fit processes all passed, but some overlapped compilation and
are excluded from the final timing series.

<details>
<summary>Reproduce the two isolated loops in private scratch</summary>

Save the two sources below in scratch as `transition.cpp` and
`branch.cpp`. Use the probe invocation in Reproduction on A to obtain
`A-mosaic-aa.json` and `A-skew-aa.json` in TMP. DATA contains the extracted
input folders. Run this time preparation once.

```sh
"$PY" - "$TMP" "$DATA" <<'PY'
import json, numpy as np, pathlib, re, sys
tmp, data = map(pathlib.Path, sys.argv[1:])
times = []
for case in ('mosaic-aa','skew-aa'):
    rates = json.loads((tmp/('A-'+case+'.json')).read_text())['rates']
    tree = (data/case/'start.nwk').read_text()
    lengths = [float(x) for x in re.findall(r':([0-9.eE+-]+)', tree)]
    assert len(lengths) == 19998
    times.extend(sorted({t*r for t in lengths for r in rates}))
assert len(times) == 100870
np.array(times, np.float64).tofile(tmp/'both.times')
PY
```

Link each driver as for the fit probe. For each selected build use
the following invocations in the stated arm orders. The transition
driver accepts an optional output file for one pass of full matrices.
The branch driver hashes all ordered score and derivative doubles and
reports the scratch size. Here it packed 64,512 doubles.

```sh
for name in transition branch
do
  c++ -std=c++20 -O3 -DNDEBUG -I"$src/include" "$TMP/$name.cpp" \
    "$build/libaioi_core.a" -L"$build/lib" -lhmsbeagle "-Wl,-rpath,$build/lib" -o "$build/$name"
done
"$build/transition" "$TMP/both.times"
"$build/branch" 0 8192
"$build/branch" 768 8192
"$build/branch" 1 1024
```

```cpp
#include "aioi/likelihood.hpp"
#include <iostream>
#include <cstdio>
#include <fstream>
#include <chrono>
#include <iomanip>
#include <algorithm>
#include <stdexcept>
int main(int argc,char** argv) {
    const auto s=aioi::make_substitution(aioi::parse_model("LG+R4",aioi::Datatype::aa),aioi::Datatype::aa);
    std::ifstream in(argv[1],std::ios::binary);
    std::vector<double> times;
    double length;
    while(in.read(reinterpret_cast<char*>(&length),8)) times.push_back(length);
    if (!in.eof() || times.empty()) return 1;
    double checksum=0;
    std::ofstream out;
    if(argc==3) out.open(argv[2],std::ios::binary);
    for(int r=0;r<(argc==3?1:12);++r) {
        std::size_t i=0;
        for (double t:times) {
            const auto p=s.transition(t);
            if (argc==3) out.write(reinterpret_cast<const char*>(p.data()),3200);
            checksum+=p[(i++)%400];
        }
    }
    std::cout<<std::setprecision(17)<<"{\"times\":"<<times.size()<<",\"checksum\":"<<checksum<<"}\n";
    return argc==3 && !out;
}
```

```cpp
#include "aioi/likelihood.hpp"
#include "aioi/detail/branch_trials.hpp"
#include "aioi/sha256.hpp"
#include <iostream>
#include <chrono>
#include <iomanip>
#include <cmath>
#include <string>
#include <ctime>
int main(int argc,char** argv) {
    const auto n=std::stoul(argv[1]);
    const auto count=std::stoul(argv[2]);
    auto tree=aioi::parse_newick("(a:0,b:0);",false);
    const auto tip=tree.nodes[tree.root].children.back();
    const auto model=aioi::make_substitution(aioi::parse_model("LG+R4",aioi::Datatype::aa),aioi::Datatype::aa);
    aioi::SequenceLikelihood engine(aioi::parse_fasta(">a\nCC\n>b\nCE\n","aa"),model);
    const auto edge=engine.edge_likelihood(tree,tip);
    auto expanded=edge;
    if(edge.pattern_weights.size()!=2 || edge.inside[4]!=1 || edge.inside[86]!=1) return 2;
    expanded.pattern_weights.assign(768,1.);
    for(auto field : {&aioi::EdgeLikelihood::coefficients,&aioi::EdgeLikelihood::inside,&aioi::EdgeLikelihood::outside,&aioi::EdgeLikelihood::log_scales}) {
        auto& values=expanded.*field;
        const auto& pair=edge.*field;
        const auto k=pair.size()/2;
        values.clear();values.reserve(k*768);
        for(int i=0;i<768;++i) {
            const auto offset=n && (i+1)%n==0?k:0;
            values.insert(values.end(),pair.begin()+offset,pair.begin()+offset+k);
        }
    }
    expanded.prepare_mixture();
    expanded.lg_branch_category_packets=true;
    std::vector<double> scratch;
    aioi::detail::BranchTrials trials(expanded,&scratch);
    std::vector<double> results(count*4);
    std::cout<<std::setprecision(17)<<"{\"packed\":"<<scratch.size();
    for(int pass=0;pass<2;++pass) {
        auto start=std::chrono::steady_clock::now();auto cpu=std::clock();
        for(unsigned i=0;i<count;++i) {
            const auto t=.0004+double(i%1024)*1.e-6;
            if(pass) {
                const auto d=trials.derivatives(t);
                for(int j=0;j<3;++j)results[i*4+j+1]=d[j];
            } else results[i*4]=trials.evaluate(t);
        }
        double wall=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
        std::cout<<",\"wall"<<pass<<"\":"<<wall<<",\"cpu"<<pass<<"\":"<<double(std::clock()-cpu)/CLOCKS_PER_SEC;
    }
    double delta=0;
    for(unsigned i=0;i<count;++i) {
        for(int j=0;j<4;++j) if(!std::isfinite(results[4*i+j]))return 3;
        delta=std::max(delta,std::abs(results[4*i]-results[4*i+1]));
    }
    if(argc>=4){auto* out=std::fopen(argv[3],"wb"); if (!out || std::fwrite(results.data(),sizeof(double),results.size(),out)!=results.size() || std::fclose(out))return 4;}
    std::cout<<",\"diff\":"<<delta<<",\"digest\":\""<<aioi::sha256(std::string((char*)results.data(),results.size()*sizeof(double)))<<"\"}\n";
}
```

</details>

## Matched search limits

One process per input and arm with the Linux command below, no warm-up.
Order was Mosaic A, Skew S, Mosaic S, Skew A, Mosaic C, Skew C, with
additional exploratory runs before C. Builds, tests and other jobs
overlapped unevenly. These are single observations only. Phase times
are inclusive seconds. The CPU and wall columns cover whole processes.

| Input / arm | Wall | CPU | Peak MiB | Fit | Branch | Edge value | Edge derivatives | Verification |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic A | 298.92 | 778.41 | 5,626.0 | 109.34 | 159.91 | 7.96 | 8.49 | 15.34 |
| Mosaic S | 325.69 | 826.02 | 5,624.5 | 89.83 | 212.05 | 11.14 | 20.12 | 8.74 |
| Mosaic C | 414.65 | 820.67 | 5,560.0 | 132.26 | 256.55 | 11.91 | 14.57 | 7.18 |
| Skew A | 301.10 | 726.04 | 5,629.4 | 90.41 | 186.44 | 7.95 | 9.04 | 12.33 |
| Skew S | 338.60 | 726.19 | 5,634.8 | 99.57 | 209.63 | 10.53 | 18.73 | 11.15 |
| Skew C | 277.45 | 727.78 | 5,636.8 | 73.37 | 182.72 | 8.42 | 9.97 | 9.09 |

All six returned feasible partial results at 655,360 evaluations
(exit 6, 491,520 boundary and 163,840 main), with one accepted move,
zero completed rounds and one final verification each. No internal
wall stop, missing result, failure or timeout. The 7,200 s ceiling
did not equalize consumed time. There is no convergence claim.

S and C made the same number of edge value and derivative calls
in each case. Mosaic used 370,289 and 212,733. Skew used 370,295
and 212,869. The inclusive derivative wall time was lower for C
on both. Process CPU moved from 826.02 to 820.67 s on Mosaic
and from 726.19 to 727.78 s on Skew. Wall moved in opposite
directions. These runs establish matched work and returned scores.
They cannot establish a speedup.

| Input | J A / S and C | Branch updates A / S and C | Raw RF truth / start | Uniformization − reported sequence A / C |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | −4297652.141463 / −4297645.174716 | 34,231 / 34,244 | 600 / 2 | −1.602e−7 / −1.863e−9 |
| Skew | −4234784.374152 / −4234779.076277 | 34,312 / 34,325 | 626 / 4 | −1.425e−7 / −3.725e−9 |

The independent calculation used the returned lengths and model.
A missed the 10⁻⁷ limit on both returns. The corrected scores differ
from A by +6.967 and +5.298 nats in J. Search paths can change when
a trial moves across an acceptance boundary. Raw RF is the symmetric
difference of nontrivial unrooted split sets, 9,997 per tree.
S and C matched exactly on length-bearing Newick, ordered search
trace, species quality, model and Q, scores, reconciliation state,
search, diagnostics, charge ledger, warnings and all 78 counters.
The earlier layered trial also matched S on these fields for both
inputs.

Every local search and safety run in the tables passed the run schema
and matched stdout to the saved run JSON. Each retained 1,005 warnings,
including 1,000 complete-detection notices, plus local search,
traceback, shortlist, assumed quality and unused length notices.
Final reconciliation residuals were at most 1.10 × 10⁻¹¹ against
a 10⁻⁶ threshold. Independent pruning checks only the sequence term.
The independent audit commands covering A's two gappy returns exited 1.
Both S and C passed on both inputs.

## Safety checks

Each row below is one C process without warm-up on the shared host,
except for the additional DNA baseline marked A. All seven returned a feasible partial result with exit 6, one final
verification, zero prior and no missing, failed or timed-out process.
The signed error uses independent uniformization on the **returned**
tree with its own rates and weights. Time includes verification and exit.

| Control | Charges | J | RF truth / start | U − sequence | Wall / CPU s | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic 4.5 s | 1 | −5387376.374409 | 602 / 0 | −4.657e−9 | 29.30 / 18.44 | 5,530.5 |
| Mosaic 15 s | 18,252 | −5339218.991957 | 602 / 0 | −9.313e−10 | 36.03 / 29.97 | 6,087.5 |
| X1-A LG | 1,619,997 | −4368839.401831 | 120 / 2 | −2.794e−9 | 33.52 / 44.41 | 6,898.3 |
| X1-A LG0 | 1,619,997 | −4369269.389088 | 120 / 2 | −2.794e−9 | 37.28 / 48.90 | 6,912.1 |
| X1-A LG zero and high | 39,997 | −4405388.929542 | 120 / 2 | +2.794e−9 | 70.48 / 45.75 | 6,485.3 |
| X1-B GTR A | 1,939,997 | −6990942.630231 | 126 / 2 | −1.863e−9 | 13.39 / 19.65 | 11,196.0 |
| X1-B GTR C | 1,939,997 | −6990942.630231 | 126 / 2 | −1.863e−9 | 10.60 / 18.94 | 11,197.1 |

For the wall controls substitute 4.5 and 15 for 7,200 s in the
search command. Under load, the initial evaluation alone took the
short run to 9.297 s of search, an overshoot of 4.797 s. The longer
control performed 875 branch updates in 15.655 s, an overshoot of
0.655 s. Final verification separately took 16.653 and 17.473 s.
Both stopped with `max-wall-seconds` and retained a verified tree.
In-flight work can exceed the search allowance.
For the remaining rows use the
[fixed CLI recipe](lg-matrix-stability-20261226.md#fixed-cli-controls-and-ranking),
including its zero and high-rate variants. These stopped at their
evaluation limits, each with one accepted move. Early LG target counts
were 1,561,463, 1,560,573 and 0. The independent reader initially assumed
gaps in every case. It now checks X1-A as ungapped. All four fixed controls
and both deadline checks passed the original tolerance.
The GTR pair agreed on all audited fields including 480 reused scale
blocks and the full ordered trace. The earlier layered trial also
passed the three fixed AA controls and its 4.5 s deadline check.
That search reached 6,497 evaluations and 316 branch updates in
4.766 s. Different wall-limited workloads preclude ranking the trials.

The expanded AA tests retain the original LG and WAG 120-term
uniformization, identity, tiny times, threshold neighbors, saturation,
reversibility, row sums, invalid distances, ambiguity and rare-branch
tests. Applied to A, the new suite failed the relative transition check.
For 768 C/E mismatches and a zero-length sister, at 5 × 10⁻⁶ the
expanded score error fell from 1.814 × 10⁻⁴ to 2.692 × 10⁻¹⁰ nats.
Across lengths 10⁻¹², 5 × 10⁻⁶, 0.00035 and 0.001, C's maximum relative
gradient and curvature errors against rQP and r²Q²P were below 4.6 × 10⁻¹⁴.
The extra mixed test puts rare sites at zero-based 7, 8, 509 and 767.
It checks packed versus ordinary order exactly and checks contributions
against separate regular and rare profiles.

In the scratch branch driver, intercept array allocations after packing
at exactly 12,800 bytes for evaluation and 38,400 for derivatives. Throw
`std::bad_alloc` on every matching request. At lengths 0.0004 and 0.001,
with one or 768 rare sites, all 12 denials recovered to identical values
and derivatives. Repeat with a 1 GiB `MemoryBudget` and then without
injection. The budgeted calls made zero such requests and both repeats
matched. The existing allocation test recovered correctly on 368/368
injected failures.

| Focused CTest run | Passed | Wall s |
| --- | ---: | ---: |
| Release, references off | 48/48 | 86.67 |
| Release, references and benchmarks on | 9/9 | 52.67 |
| Native large workspace with `AIOI_FIT_REUSE=1` | 1/1 | 54.92 |

No CTest failures, skips or timeouts. AA ran 25,959 checks and exact
edges ran 36,240. The reference run includes six oracles and three
native tests. After moving the first mixed-case mismatch to lane
seven, the final AA binary passed again in both native builds
(CTest 1/1 in 0.37 s and direct execution). All 49 core objects matched
across the three C build directories.
Initial clean builds of A, S and both experimental configurations shared
100 compiler warnings, including 51 signedness conversions and 23
shadowed names. The final incremental likelihood rebuilds repeated
the same 34 warnings in that file. Configuration emitted no warnings.
All 21 preserved specification files matched their manifest. Direct Darwin `time -l` could not read
the clock rate. The probes were rerun under `wait4` with actual exit
status, CPU and peak RSS.

## Reproduction

Use fresh scratch directories. A is the supplied source and C is a
clean copy. BG points at the pinned local dependency, PY at the development
interpreter. Put the DTLX package directory before the general package
directory on PYTHONPATH. The [prior receipt](handoff-linux-20261225.md#builds-and-reproduction)
defines the Linux environment and archive. SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`
was verified before extraction. Reject absolute names, traversal,
duplicates, links and special entries, then use Python's tar data
filter into an empty directory. All 30 input hashes and the ordered
inventory digest `2120d1def46b6a8b52377736a9bd2e0bfd1da9be22c1fef72b44f9c368ebc538`
matched. The etahour plan hash also matched the handoff.

<details>
<summary>Reconstruct S in a separate clean copy before building the three arms</summary>

The older patch uses context-free insertions. The branch section in
this snapshot starts 122 lines later. Move those hunk coordinates and
apply the same centering to the new fit-only kernel. S intentionally
retains whole-trial restarts. The script writes exclusively to S.

```sh
"$PY" - "$A" "$S" <<'PY'
import pathlib, re, subprocess, sys
a, s = map(pathlib.Path, sys.argv[1:])
assert a.resolve() != s.resolve()
patch = (a/'benchmarks/streamed_spr/lg_matrix_stability.patch').read_text()
def shift(m):
    if int(m[1]) < 5000:
        return m[0]
    return f"@@ -{int(m[1])+122}{m[2] or ''} +{int(m[3])+122}{m[4] or ''} @@"
patch = re.sub(r'@@ -(\d+)(,\d+)? \+(\d+)(,\d+)? @@', shift, patch)
subprocess.run(['patch','-p1','-F0'], input=patch, text=True, cwd=s, check=True)
file = s/'src/sequence/likelihood.cpp'
code = file.read_text()
before = '        for (unsigned k = 0; k < 20; ++k) decay[k] = std::exp(model.eigenvalues[k] * length);'
assert code.count(before) == 1
code = code.replace(before, '''        const bool centered = -*std::min_element(model.eigenvalues.begin(), model.eigenvalues.end()) * length <= 1.;
        for (unsigned k = 0; k < 20; ++k) {
            const double x = model.eigenvalues[k] * length;
            decay[k] = centered ? std::expm1(x) - x : std::exp(x);
        }''')
before = '            const auto value = out[i] * factors[i];'
assert code.count(before) == 1
file.write_text(code.replace(before, '''            double value = out[i] * factors[i];
            if (centered) {
                value += length * model.q[i];
                if (i % 21 == 0) value += 1.;
            }'''))
PY
```

</details>


```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
patch -d "$C" -p1 -F0 -i "$A/benchmarks/streamed_spr/protein_transition_speed.patch"
for arm in A S C
do
  src="$A"
  if test "$arm" = S
  then
    src="$S"
  elif test "$arm" = C
  then
    src="$C"
  fi
  build="$TMP/build-$arm"
  cmake -S "$src" -B "$build" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF
  cmake --build "$build" --parallel 4
  c++ -std=c++20 -O3 -DNDEBUG -I"$src/include" "$A/benchmarks/cpu_budget_r4/model_fit_probe.cpp" \
    "$build/libaioi_core.a" -L"$build/lib" -lhmsbeagle "-Wl,-rpath,$build/lib" -o "$build/fit"
done
build="$TMP/build-C"
"$build/fit" "$DIR/alignment.fa" "$DIR/start.nwk" aa 18 8 classes
cmake -S "$C" -B "$TMP/ref" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$TMP/ref" --parallel 4
ctest --test-dir "$build" --parallel 4 --timeout 1500 --output-on-failure \
  -R '^(sequence_|aa_|edge_|spr_|shared_root|large_native|native_|beagle_|model_|memory_|streaming_|optimizer_|candidate_|parameter_|ml_bounds|cpu_budget|rate_reuse|cli_contract|analysis_contract|validate_|progress_|timing_|directional_root)'
ctest --test-dir "$TMP/ref" --parallel 4 --timeout 1500 --output-on-failure \
  -R '^(aa_cli_independent|free_rate_independent|native_directional_codon|mixture_root|nonreversible_root|model_transfer)_reference$|^aa_correctness$|^edge_exact_regression$|^large_native_workspace_correctness$'
AIOI_FIT_REUSE=1 ctest --test-dir "$build" --parallel 4 --timeout 1500 \
  --output-on-failure -R '^large_native_workspace_correctness$'
```

Only the CLI and probe dependencies are necessary for timing. Local A
and S builds targeted `aioi`, with AA and exact edge tests also built
on S. DIR is either extracted `mosaic-aa` or `skew-aa`.

### Linux comparison to run separately

Use the [handoff build and environment](handoff-linux-20261225.md#builds-and-reproduction)
with GCC 13.2, the original include flag, default CPU dispatch and eight
bound physical cores on the same host per pair. Compare S with C on
both gappy inputs, with A as the numerical baseline. Preselect both
655360 and 2400000 for CAP. Use fresh OUT directories, one warm pair
then at least three measured pairs per input and cap with alternating
order. Use GNU time for process wall, CPU and peak KiB. Preserve
timeouts, incomplete results and partial exits. Check search work and
scientific outputs before interpreting a timing difference.

```sh
mkdir "$OUT"
rc=0
"$BIN" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype aa --model LG+R4 --reconciliation DTLX --parameter-mode ml \
  --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
  --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations "$CAP" --max-rounds 100000 --max-wall-seconds 7200 \
  --profile-timing "$OUT/timing.json" --prefix "$OUT/aioi" \
  --progress-log "$OUT/progress.jsonl" --progress-interval 10 --freerate-scale-step off \
  >"$OUT/stdout" 2>"$OUT/stderr" || rc=$?
printf 'exit %s\n' "$rc"
test "$rc" -eq 6 && cmp "$OUT/stdout" "$OUT/aioi.run.json"
```

The supplied Linux plan also has an external 7,440 s limit. Local
prefixes used its argument arrays with fresh paths, without scheduler
binding or an external timeout. Neither the
[earlier endpoints](handoff-endpoints-20261226.md) nor the historical
prefixes measure C. Linux execution including AVX-512F, the longer
cap, full suite, five-method comparison and status update remain with
integration. No long sanitizer run was performed here.

| SHA-256 | Item |
| --- | --- |
| `8759f578df1c10adf5497c7164177d8d99149776478dbf6be27bfbd249a1f501` | A likelihood source |
| `cbb5b4429da8ecff0af1188507439d597e5fc964cf0a2d0dc5fda00156e857f9` | S likelihood source |
| `8574ec77c8cde5d63eb9ff222ac962cec4ebf992707e0d7beb41da185eb388dd` | C likelihood source |
| `1599a2b366e0cf84d2fc81f27e5bf9ebf86368df2cf33554baeb621575c16347` | C AA tests |
| `f0a3b8f103c0d88d23beaf9058e1de2686cfaf735780a24e65c63898581cb398` | Standalone patch |

The patch applied at zero fuzz and reproduced both tested source files
byte for byte. A zero-fuzz dry run of `sparse_conflict_rescue.patch`
after C succeeded. This checks applicability only.
