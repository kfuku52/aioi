# RAM improvement review, 2026-10-25

The actual common0.1.9-dev also passes all18 RAM conditions,216 processes,90 measured exact-output pairs plus18 warmup pairs and the registered RSS/CPU gates. [Final evidence](../accuracy_12_20261025/integrated_evidence.json) records native59/59, mathematical-reference72/72, full ASan/UBSan59/59, installed empty-PATH contracts and five-method560/560. In this final run the1000-tip DTLX gradient peak is201.531 to8.141MiB and10000-taxon compression352.375 to243.281MiB. These final observations are separate from the RAM-only historical table below; the CPU-eligible cells have no user-CPU increase. Kernel peaks do not establish a general full-inference memory limit.

Twelve separate subagents reviewed published main
`2814e623f442e142275b6ba9ccd88cc2b7c87614`. Independent second-stage reviews
checked the shortlisted sequence and reconciliation changes. Their static
estimates are separate from measured process RSS. Pre-existing primary-checkout
changes are excluded from this isolated worktree.

The RAM adoption experiment uses published main
`3d825c9b5753b2a47c93d69879f5966c7b5d1ee8` (0.1.7-dev) as its comparison
base and retains its certified sequence candidate frontier implementation. Its
intermediate RAM candidate is0.1.8-dev. The first0.1.6-based experiment remains
historical evidence for rejecting proposal02. Final coordinated delivery combines
the selected RAM, speed and accuracy changes on `0ac8c26` as0.1.9-dev and checks
that actual final source/binary; the adoption experiment is not substituted for it.

| # | Proposal | Decision after review |
|---|---|---|
| [01](proposals/01/report.md) | Compact immutable tip partials | Defer: large potential; requires every native kernel/layout consumer to change |
| [02](proposals/02/report.md) | One outgoing numeric message row | Reject: RSS falls, but measured edge workloads slow by8–20% |
| [03](proposals/03/report.md) | Separate verifier workspace lifetimes | Defer: search buffers are already released; added saving may not affect peak |
| [04](proposals/04/report.md) | Index-only ordered pattern dictionary | Selected locally: removes duplicate mask columns with unchanged ordering |
| [05](proposals/05/report.md) | Compact repeat representative IDs | Defer: under0.5% of representative AA native storage |
| [06](proposals/06/report.md) | Implicit ordered transfer recipients | Selected locally: replace quadratic stored lists with linear interval metadata |
| [07](proposals/07/report.md) | Share species-count vectors | Defer: ownership, cache accounting and factorial corrections require a new internal representation |
| [08](proposals/08/report.md) | Smaller adaptive caches | Defer: can increase joins/solves and does not bound total RSS |
| [09](proposals/09/report.md) | Move dense assembly buffer into LU | Selected locally: preserve original coefficients and residual checks without a third matrix |
| [10](proposals/10/report.md) | Pack dated active-branch grids | Defer: boundary/Hermite/public dense-layout contracts need broader work |
| [11](proposals/11/report.md) | Release gradient values after last use | Selected locally after deeper review: preserve X1 grandchild dependencies and release dead numeric rows |
| [12](proposals/12/report.md) | Reduce retained search trees | Defer: production already streams candidates; further releases can alter rescue/rescoring |

The first four-change experiment is preserved as `paired-v1`, including all14
cells, warmups, five measured pairs per cell and all failures/statuses. All84
pairs have exact scientific stdout checksums. Proposal02 was removed after its
CPU/runtime regression. The confirmation keeps every original cell and repeats
short setup kernels inside a process to resolve timer quantization; the workload
registration is [cells.json](../../benchmarks/ram_20261025/cells.json).

Four extra gradient cells were registered before gradient timing. They cover
DL/DTL/DTLX, eta0 with and without its derivative, balanced1000-tip and ladder
inputs. The analytic optimizer is an explicit CLI option; its kernel benefit is
not a claim about the default legacy optimizer. A paired analytic-DTLX CLI
control is retained alongside all three ordinary native methods.

The second-stage review found an unchecked invalid-node access in the recipient
view constructor. Checked access and empty/out-of-range root/child regressions
were added. The byte-eviction test uses160 rather than128 species so it still
crosses the same byte threshold after the third dense matrix is removed.
No check, tolerance, model, reference verification or cache limit is weakened.

See [protocol](protocol.md), [sequence review](selected-review-03.md), and
[reconciliation review](selected-review-07.md). Final measurements and delivery
evidence are added after confirmation and all required gates complete.

<!-- BEGIN FINAL MEASUREMENTS -->
## RAM adoption confirmation

Native tests pass (52/52). All18 registered cells completed with one warmup and five alternating measured pairs each. All216 attempts succeeded; all108 scientific output pairs, including warmups, matched exactly. The CPU gate rejects a median regression above10% where baseline user time is at least0.2s; shorter cells remain timer-limited. Four changes passed together, so overlapping savings are not added as independent gains.

| Workload | Before peak MiB | After peak MiB | RAM change | Before user s | After user s |
|---|---:|---:|---:|---:|---:|
| edges / 100 / 512 / GTR+G4+I / balanced / unique | 69.859 | 69.359 | -0.7% | 0.0600 | 0.0600 |
| edges / 100 / 256 / LG+G4+I / balanced / unique | 157.266 | 157.000 | -0.2% | 0.2100 | 0.2100 |
| branches / 32 / 128 / LG+G4+I / balanced / unique | 29.750 | 29.625 | -0.4% | 0.0900 | 0.0900 |
| edges / 64 / 256 / LG+G4+I / ladder / unique | 101.484 | 101.281 | -0.2% | 0.1300 | 0.1300 |
| edges / 1000 / 32 / JC / balanced / unique | 10.906 | 10.641 | -2.4% | 0.0800 | 0.0800 |
| edges / 100 / 1024 / LG+G4+I / balanced / repeat | 20.922 | 20.891 | -0.1% | 0.0200 | 0.0200 |
| context / 1000 / 0 / JC / balanced / unique / 20 | 35.797 | 4.016 | -88.8% | 0.2100 | 0.0200 |
| context / 2000 / 0 / JC / balanced / unique / 20 | 131.812 | 6.078 | -95.4% | 0.7700 | 0.0400 |
| context / 128 / 0 / JC / ladder / unique / 20 | 3.016 | 3.250 | +7.8% | 0.0000 | 0.0000 |
| dense-context / 256 / 0 / JC / balanced / unique / 10 | 18.953 | 16.828 | -11.2% | 0.3200 | 0.3200 |
| dense-context / 512 / 0 / JC / balanced / unique / 3 | 35.203 | 19.141 | -45.6% | 0.6200 | 0.6300 |
| compress / 1000 / 1024 / JC / balanced / unique / 20 | 31.656 | 23.531 | -25.7% | 0.0800 | 0.0700 |
| compress / 10000 / 1024 / JC / balanced / unique / 5 | 442.438 | 225.062 | -49.1% | 0.4800 | 0.4800 |
| compress / 1000 / 1024 / JC / balanced / repeat / 20 | 15.547 | 15.375 | -1.1% | 0.0500 | 0.0400 |
| gradient / 128 / 0 / DL / ladder / unique | 5.203 | 2.906 | -44.1% | 0.0000 | 0.0000 |
| gradient / 128 / 0 / DTLX0 / balanced / unique | 5.859 | 3.422 | -41.6% | 0.0200 | 0.0200 |
| gradient / 1000 / 0 / DTL / balanced / unique | 185.281 | 5.797 | -96.9% | 0.4300 | 0.4200 |
| gradient / 1000 / 0 / DTLX / balanced / unique | 201.531 | 8.094 | -96.0% | 2.0300 | 1.9700 |

These measurements compare the recorded3d825c9 baseline and the RAM-only candidate. They do not substitute for final integrated-source verification. The four selected changes are now combined with the speed and accuracy work, and that actual final source/binary passes the separate checks linked above. Historical RAM-only values remain unchanged.

[All evidence](evidence.json) · [Initial rejected-candidate measurements](measurements-v1.json) · [Confirmation samples](measurements-v2.json)
