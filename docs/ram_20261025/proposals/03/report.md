# Proposal 03: serialize independent final verifier workspaces

Baseline: published main eff831a167416dc02db9dba8c5941ce0920d78c7 (0.1.6-dev). Read only frozen source with git show. No production changes, builds or timings.

Recommendation: **defer unless targeted peak-RSS measurements justify adoption**. A minimal candidate is available, but its benefit is bounded and may be masked by earlier search peaks. Existing search-workspace release is already implemented; constructor laziness does not help ordinary CLI because initial whole-tree scoring needs BEAGLE anyway.

Evidence:
- src/sequence/likelihood.cpp:668-698: native shared-root mode opts in only for incremental, requested, >=1000 taxa; other constructors create BEAGLE immediately.
- src/sequence/likelihood.cpp:699-715: release_workspace already drops BEAGLE, native slabs, directional messages and metadata.
- src/cli/analysis.cpp:340: search sequence workspace is already released before final verification.
- src/cli/analysis.cpp:344-350: fresh final_sequence BEAGLE is constructed, fresh final_dtl is constructed, then both are scored while both workspaces remain live.
- src/cli/analysis.cpp:355: final_sequence dies after combined score validation. At :389 final_dtl already dies before rate diagnostics.
- src/search/nni.cpp:19-23: objective is sequence+reconciliation+parameter_prior; candidate preserves exact expression, order, ascertainment semantics and 1e-7 check.

New candidate: score the fresh sequence verifier, destroy it, then construct/evaluate fresh reconciliation verifier. Keep final_dtl alive for existing root-support/traceback consumers. There is no recomputation or mathematical change. Candidate patch saved as /tmp/aioi-ram03/candidate.patch; it has not been compiled or applied to production. It changes verification_scoring phase call count from one to two for reconciliation cases; their measured totals still cover the same score work, and existing timing test only asserts final_verification calls=1.

Storage estimate, NOT measured RSS: let T tips, P unique patterns, K categories, N states. Requested BEAGLE partials/matrices/manual scalers have conservative no-padding numeric subtotal B >= 8*((2*T-1)*P*K*N + T*P + 2*T*K*N*N). Additional scratch, eigen buffers, row pointers and CPU padding are omitted. P=1000 estimates: T100 JC 6.86MiB, DNA+G4+I 31.25MiB, AA+G4+I 155.64MiB; T1000 68.88,313.87,1563.26MiB respectively. Exact rows saved in storage-estimates.json.

Let D be final reconciliation verifier storage, C all other still-live storage. Current final-stage peak approx C+B+D; serialized approx C+max(B,D). Potential stage saving min(B,D), not all B. Ordinary undated dense DTL D can be modest compared with AA BEAGLE B, so explicit-recipient removal likely has higher priority. Dated species*time storage may make serialization more useful. Allocator retention and earlier peaks can entirely mask process RSS gain.

Before adoption: serial alternating five-repeat baseline/candidate /usr/bin/time -l measurements after warmup; fixed evaluate at 100/1000 tips, balanced/ladder, P~1000, JC/GTR+G4+I/LG+G4+I, DL/DTL/DTLX; one dated multi-epoch case using unchanged half-step final verifier. Compare scientific JSON fields, Newick, trace, root support, prior, budgets, exit codes and traceback. Include no-reconciliation and infeasible cases. Run native/reference/sanitizer CTest and required complete five-method comparison with actual changed binary. If RSS flat or wall regression material, retain deferred status; less simultaneously owned storage is not an observed RAM improvement.
