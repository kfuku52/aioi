# Proposal 07: immutable species-count metadata for inside values

## Decision

**Defer the implementation in this RAM round.** This is mathematically valid and can remove up to about20% of DTL inside payload, but needs a separate internal cached-value representation and bounded metadata ownership. It is a substantially wider change than removing unused recipient lists or outgoing message payloads. No RSS/timing result is claimed. No production source, build, timing, commit or push was performed.

Scope inspected: published commit `2814e623f442e142275b6ba9ccd88cc2b7c87614`, clean RAM worktree, repository AGENTS and benchmark-performance skill.

## Existing allocation and exact semantics

- `include/aioi/reconciliation.hpp:16–20`: public `Inside` contains owning `vector<double> values`, owning `vector<unsigned> counts`, and `log_scale`. Replacing `counts` by a shared pointer would break source-level API and observable value-copy semantics.
- `src/reconciliation/undated.cpp:739–758`: a leaf allocates one count per species; join adds all counts and applies the labelled-copy correction `lgamma(u+1)+lgamma(v+1)-lgamma(u+v+1)`. Optimized disjoint counts skip exactly-zero terms. This correction is essential for multiple genes mapped to one species; counts cannot be replaced by presence bits.
- `:44–47`: channel mixing copies counts from the first raw term into F. All terms have the same observed leaf multiset, so these counts are mathematically identical even though their numeric inside values and tokens differ.
- `:115–132`, `:918–926`, `:985–993`: cached raw B and channel-applied F each own complete Inside objects. F entries for the same shape at different eta values also duplicate invariant counts. Raw virtual joins can have the same multiset in different nested constructions.
- `:124–147`: interned Shape metadata is already a natural immutable owner; weak interning lets dead candidate shapes disappear. Shape children and species mapping determine counts without rates or eta. However current Shape objects are per backend, not in shared Context.
- `:713–715`: rate clones share immutable Context but rebuild their shape/numeric caches. Sharing only Context does not currently share count vectors. Do not share extinction/inside numerics across parameter generations.
- `:298–299`, `:213–220`, `:990–993`: cache byte accounting includes every count vector and influences eviction cadence. Reducing charged bytes would admit more numeric entries and change cached operand provenance, so first exact-equivalence prototype should retain historical logical cache charges while measuring physical storage separately.

## Quantitative bounds (not RSS measurements)

For S species tips, N=2S−1 species branches, E retained numeric values, current count payload is `4*S*E` bytes. Numeric value payload is `8*N*E` bytes. Counts approach20% of these two arrays combined at large S. Pointer/control-block/metadata overhead reduces the actual gain.

| S | E | Current count payload |
|---:|---:|---:|
|50|199 (100-gene full tree)|0.038MiB|
|1000|1999 (1000-gene full tree)|7.626MiB|
|1000|19999 (10000-gene full tree)|76.290MiB|
|1000|4096 values before byte-limit effects|15.625MiB|

These are upper bounds for eliminating counts entirely, not the savings from sharing. The64MiB default inside-cache byte limit means4096 full species1000 values cannot all fit: values alone exceed62MiB, and counts add another15.6MiB. Around20% of a fully occupied large-S numeric cache could be count storage before metadata overhead. Evaluation-local owners can exceed retained-cache limits, so a single full traversal has a separate peak. Rate-trial backends have their own total4MiB retention policy; do not multiply64MiB by every rate trial.

Dense immutable sharing across K numeric versions of each of M shapes saves approximately `4*S*M*(K−1)` bytes minus shared ownership cost. With K=1, sharing adds overhead. Sharing counts only inside each backend therefore helps most for DTLX eta/raw/F duplication, less for eta0 with one numeric F per clade.

A sorted sparse vector of `(uint32 species_id, unsigned count)` takes about8*k bytes for k occupied species versus4*S dense bytes, so sparse payload wins only below k<S/2. Balanced trees have many small clades and are attractive; ladder trees and full-size virtual joins have dense large clades. A hybrid dense/sparse representation is needed. Dense16-bit counts alone are not safe: public join may exceed the observed gene count (`:750–755` explicitly supports that), and no saturation is permitted.

## Smallest safe future design

Keep public Inside, public leaf/join, legacy evaluator, dense verifier and gradient reference unchanged. Introduce a private optimized CachedInside with immutable shared count metadata plus owning numeric values/scales. Provide internal numeric join and mixture helpers so cached operations never materialize an owning public count vector. Leaf metadata comes from species index; count metadata for ordinary and virtual joins is interned by immutable multiset/shape identity. Immutable count owners must survive numeric-cache eviction and local nested joins. Use weak interning with bounded periodic collection, as current shapes do, rather than an immortal map keyed by every candidate.

Do not derive count identity from numeric tokens: those tokens differ by rates/eta and deliberately distinguish raw B from F. Do not assume all values sharing species presence have equal multiplicities. A later cross-rate metadata pool may live in a separate shared search-scoped owner; mutable caches must not be added unsafely to const Context or change independent-verifier ownership.

Preserve ascending species iteration and the current lgamma values/addition order. Shared counts can optionally include precomputed label corrections for fixed ordered child count pairs, but this would be a separate CPU optimization requiring its own measurements.

## Required verification before reconsidering

Use fixed-work balanced/ladder gene trees at100/1000 species, single-copy and strongly multi-copy mappings, eta0/.2/1, repeated eta values, rate clones, tiny cache budgets and forced eviction. Compare every public Inside.counts and log scale exactly; compare summed likelihoods and work counts against unmodified HEAD and the independent legacy/dense paths. Include raw virtual joins, reordered nodes/children, rollback, exception injection and empty-cache recomputation. Test public joins that exceed the observed mapping count. Measure C++ live/peak bytes and process RSS separately, plus full-inference wall/CPU; reject increased total RAM due to metadata retention. Run native/reference/sanitizer and standing five-method gates if adopted.
