# P07: memoize recipient means for repeated Inside operands

Assessment: **do not adopt in this small-change round; defer pending an explicit
bounded-cache design and evidence of enough uncached operand reuse**. This is a
static assessment, with no timing, allocation or speed claim. No product files
were changed, no build/test/workload was run, and no candidate patch is applied.

Baseline inspected: published `2814e623f442e142275b6ba9ccd88cc2b7c87614` in
`/opt/benchmark/user/worktrees/snapshot/aioi`.
The benchmark-performance skill was read and followed.

## Real opportunity and existing reuse

`UndatedDtl::join` calls `recipient_pair_means(u.values,v.values,...)` for each
computed bilinear join (`src/reconciliation/undated.cpp:744-771`). X1's alternate
terms reuse inside operands across different joins (`:974-985`), so precomputed
means could avoid repeated species-tree sweeps. The operator depends on the
inside values and fixed recipient layout, rather than the partner operand.

However, existing raw caches already skip an entire join for an identical
**ordered** token pair (`:917-926` and `:1008-1022`), and canonical and directional
caches skip complete subtrees. Large models already fuse two recipient operators
into `PairedRecipients::means` (`:434-443`,
`src/reconciliation/paired_recipients.cpp:29-72`). The new cache can benefit only
still-uncached joins with a previously seen operand; gross X1 term counts alone
overstate its benefit. Swapping operands to improve hits is not allowed: the
legacy evaluator explicitly retains ordered arithmetic (`:1010-1012`).

## Identity and compatibility

`Inside` exposes mutable `values`, `counts` and `log_scale`
(`include/aioi/reconciliation.hpp:17-21`); `join(const Inside&,const Inside&)` is
public. Caching by object address (or values.data address) is stale after an
ordinary public mutation and after address reuse. A hash-only key is not an exact
identity. Comparing all values to validate a pointer memo reads O(n) data and
adds snapshot memory; it is not a free safety check.

A safe initial scope would therefore be the private `CachedInside` immutable
owners (`undated.cpp:116-122`). They have monotone token identities, remain alive
through borrowed shared owners during eviction, and distinguish raw B from
channel-applied F. A means cache must not merge those identities or be keyed only
by observed clade. Public join and independent reference/gradient paths must stay
uncached. `with_parameters` constructs fresh numerical state and shares only
immutable Context (`:713-715`), so means must never be inherited from another
numeric generation even if recipient layout happens to agree. Eta changes also
produce different F operands; only an unchanged numeric token is reusable.

Gradient recipient values can be signed and have a separate positive-sum
implementation (`:1054-1080`). An ordinary primal means cache is not a substitute
for any derivative operator, including at transfer==0.

## Bounded memory and eviction

One dense means vector costs `n * sizeof(double)` bytes plus ownership metadata.
At 1000 species (`n=1999`) and 4096 entries that is 65,503,232 bytes, about
**62.47 MiB**, just for new numeric arrays. The existing default inside cache
budget is 64 MiB. Keeping a second uncharged map would violate that bound.
Adding the arrays to `CachedInside` requires revising `inside_bytes`, directional
accounting, retained shared owners, `working_memory_bytes`, and eviction logic.
Charging them changes eviction cadence, so exact cached operand provenance must
be checked rather than assumed. Eager allocation also charges operands whose
means will never be reused. Retaining owners in a separate cache can hold old
inside arrays alive after their ordinary LRU entries are evicted.

These are solvable design issues, but exceed a minimal local optimization and
have no measured benefit to justify taking them on in this round.

## Required future experiment before adoption

1. Instrument uncached joins only, count per-token operand uses and n, and retain
   full paired-recipient timing/call counts. Separate DL/DTL/DTLX, eta 0/.3/1,
   cold/rate-updated/warm-root scans, cache off/tiny/default, and 8/32/128/1000
   species. Measure before changing policy; static source counts are insufficient.
2. Prototype a separately budgeted bounded private token cache or local transient
   cache. No mutable public-input memo. Retain exact scalar/paired arithmetic and
   handle one-hit/one-miss cases deliberately.
3. Compare full score/gradient/trace/candidate/work outputs, injection recovery,
   owners alive across LRU eviction, and memory accounting against an independent
   uncached backend. Retain existing failure/certificate boundaries.
4. Run warmups and seven alternating baseline/candidate process pairs under the
   study lock, recording wall/CPU/RSS and source/binary/input identities. Include
   low-reuse workloads where cache lookups or lost fusion can regress. Only then
   decide whether benefit exceeds memory/lookup costs and refresh all five methods.

Commands used for this assessment were source reads (`sed`, `rg`) only, plus
creating this report in `/tmp/aioi-perf12-p07/`.
