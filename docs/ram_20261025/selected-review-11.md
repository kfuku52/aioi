# Independent second review: selected proposal 11

Reviewed the optional `candidate.patch` again against published HEAD `2814e623f442e142275b6ba9ccd88cc2b7c87614`, including every `f[...]` read and the published `reconciliation_gradient_tests.cpp`. **No blocking correctness issue found.** This remains approval for controlled verification/measurement, not an unmeasured performance claim. No production edit/build/timing was performed.

## Ownership and last-use proof

At current internal node `id`, the ordinary term reads `f[l],f[r]`. Each optional X1 rotation reads a grandchild from one side, its sibling grandchild, and `f[c]` from the other side. `join_dual` creates fresh vectors; `p.solve` returns owning vectors, and the returned term does not borrow its operands. The nested join temporary lives through its enclosing expression and is already destroyed before the release block. Every term is fully built before any operand is released.

A node value can consequently be consumed only by its parent and, when X1 terms are built, its grandparent. After processing that grandparent, no higher ancestor directly reads the value. The children themselves remain available for the next level. The release block does not mutate topology, reorder arithmetic, change any rate, or add/repeat a solve.

## Boundary audit

| Case | Result of review |
|---|---|
|eta=0, differentiate_eta=false|No rotated terms are constructed; immediate children are dead after the ordinary term. Releasing both is safe.|
|eta=0, differentiate_eta=true|Rotated zero-weight terms supply the one-sided eta derivative, so grandchildren are retained until the grandparent consumes them. The patch uses the identical condition as term generation.|
|eta>0, differentiate_eta=false|Rotations are still required for the value and three rate derivatives; the longer grandparent lifetime is selected.|
|eta=1|The ordinary term is still constructed although its weight can be zero; all terms finish before releases.|
|All term log_scales are −infinity|The release executes before the early continue. `terms.front().value.value.counts` is an owned copy and remains valid when the output count vector is assigned. The output zero value/derivative arrays and its −infinity scale survive for ancestors.|
|Zero probability but nonzero first derivative|`normalize_dual` uses derivative magnitude for a finite scale, exactly as before; no derivative values are discarded before their final term consumer.|
|Root with two leaf children|Grandchild release is empty; after the ordinary term owns its value, explicit root-child release is safe.|
|Single-tip gene tree|No internal-node release block runs; root leaf value survives through probability/gradient extraction.|
|Arbitrary valid NodeIds|Release decisions use child links only. Postorder comes from traversal, not numeric NodeId order; no index ordering assumption is added.|
|Repeated species / factorials|Each join copies summed counts and computes its lgamma coefficient before release. Term counts own their buffers, including the first term used by the output mixture.|

Root `f[tree.root]` is never released, and no cache retains a pointer into the local `f` vector. `f[v]=Dual{}` uses noexcept vector move assignments with the standard allocator; it does not introduce a replacement allocation. The proof depends on valid tree topology, matching the original routine's precondition.

## Exact gaps in existing tests and proposed regressions

The published gradient test directly calls `evaluate_gradient(tree, eta)` only, using the default `differentiate_eta=true`. Its analytic optimizer block also sets `estimate_eta=true`. Therefore **the eta=0/differentiate_eta=false immediate-child release path is not directly covered**. The published boundary block checks only finite outputs and silently skips impossible outputs. It has no single-tip gene or explicit NodeId permutation test.

Minimum additional coverage:

1. In the existing main finite-difference loop, also evaluate `v3 = fast.evaluate_gradient(tree, eta, false)`. Compare its score with the same dense oracle and its first three rate derivatives with the same existing finite differences. Require `v3.gradient[3] == 0` (the existing default-initialized unused result lane). Exercise eta=0/.3/1. At least eta=0 is required to hit the shorter release schedule.
2. Apply a deterministic reverse NodeId permutation to the existing six-tip gene tree: new index `n−1−old`, remap every child and parent, and remap root. For both `differentiate_eta` values and eta=0/.3/1, compare the finite score and requested derivatives with the original tree within the existing tolerance. This makes the root index zero and destroys the parser's usual numeric postorder.
3. Add direct `a;` and `(a,b);` gene cases with mappings to two species and positive rates/detection. For both dimension settings and eta endpoints, compare with the dense score; require finite requested derivatives. This checks root-only and root-child releases.
4. Add one deliberately impossible detection case with at least a four-tip gene tree and one mapped species having detection zero, while another species retains positive detection and thus a nonzero ascertainment probability. Require both candidate and dense log likelihood to be `−infinity`, and requested gradients to be NaN as in the existing public behavior. This covers the all-zero early-continue route without skipping it. A frozen baseline comparison can verify NaN classification rather than subtracting infinities.
5. For deeper last-use stress, add an eight-tip ladder with repeated species mapping and positive rates. Reverse its NodeIds and check both dimension settings at eta=0/.3/1, including finite differences on the first three axes. No larger expensive randomized unit suite is needed if the fixed-work probe already compares full baseline/candidate gradients.

Existing tests already exercise eta endpoints, positive eta, repeated species, rho=1/.8/near0, crown/uniform origins, transfer/duplication zero, dense score agreement and optimizer budgets. Keep those tests and tolerances unchanged. Run the new lifetime cases under ASan/UBSan; frozen baseline/candidate score and gradient equality remains the strongest direct numerical check for this patch.

## Maintenance note

The in-code last-use comment should mention that this rule is specific to the current X1 recurrence. A future channel reading deeper descendants must extend the retained lifetime; that is the only model-extension condition identified by this review.
