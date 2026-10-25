# P12: Reuse private quasi-Newton iteration vectors

Status: **recommended for measurement and exact-trace validation**, not yet adopted.
Baseline: published main `2814e623f442e142275b6ba9ccd88cc2b7c87614`.
The benchmark-performance skill was read. No production edits, compilation,
measurement or execution of the proposed comparator has occurred.
`git apply --check` accepts the isolated patch against the clean worktree.

## Candidate

In `src/search/optimize.cpp:98-115`, retain only the private `projected`,
`direction`, `y` and `hy` vector capacities between inverse-BFGS iterations.
Declare them empty immediately before the loop; assign `g` into `projected`,
zero all `direction` and `hy` entries with `assign(n,0)`, and resize then fully
write `y`. The initial gradient, Hessian allocation/reset, norm and line search,
Armijo test, every dot/sum expression and x/g move sequence remain unchanged.
`next`, `step` and `next_g` remain local to each iteration. In particular the
analytic callback still receives a fresh empty `next_g`, preserving callbacks
that use clear/push_back or inspect its initial size/content.

After the first full iteration this can save four C++ allocations per further
full iteration, provided each fixed-size capacity is retained. An iteration
that stops at the projected norm only uses projected; one that stops during
line search never reaches y/hy. There is no gain for a single full iteration.
These are source-level allocation expectations, not measured observations.

## Static behavior and ownership review

- Initial gradient failure, invalid analytic gradient or exception: return/throw
  occurs before the four empty scratch vectors exist, preserving that path.
- `iterations=0`: empty vectors do not allocate. The initial gradient and Hessian
  still execute exactly as before.
- Projected gradient entries are copied from current g before boundary clipping;
  all direction and hy values reset to positive zero. Every y index is written
  before use, including after reset or a preceding sy<=1e-12 step.
- Early false callbacks, nonfinite scores/gradients and line-search exhaustion
  use the same branches. Scratch is destroyed on return/throw and never escapes.
- Recursion/reentrant optimizers retain invocation-local scratch; no static,
  mutable shared workspace or coupling to another parameter fit is introduced.
- Lower/upper aliasing and legally mutable externally captured bound values have
  the same read schedule. No scratch vector is exposed to a callback.
- Arithmetic operands and evaluation order are unchanged at source level. Actual
  compiled exact traces must still be compared; static review is not a numeric
  equivalence test result.
- `y` and `hy` stay allocated during the following gradient. A finite-difference
  gradient creates a/b scratch, so these can add about 2*n doubles of concurrent
  retained storage compared with the previous allocation lifetimes. The existing
  n*n Hessian dominates at larger n. Peak RSS must be measured; no memory-saving
  claim is made. Scratch capacities are released when the optimizer returns.
- Allocation failure ordinals intentionally change. Strong cleanup/independent
  retry behavior must be verified rather than demanding identical failure points.

## Comparator prepared, not run

`candidate.patch` is the only proposed production diff. `candidate.cpp` is the
complete patched translation unit. `baseline.cpp` freezes this current baseline
under namespace `aioi_p09_baseline`; it already includes the previous gradient
scratch improvement. Do not use the old historical baseline as a control.

`verification_driver.cpp` copies the tracked round2 P09 driver, keeping its
720 complete observable-trace cases (finite/analytic gradients, 0/1/multiple
axes, objective/point/value bits, budgets, boundaries, invalid analytic outputs,
exceptions, nested calls and shared bounds). It expands the old initial-only
allocation-failure sweep to finite and analytic cases with iterations 0 and 3.
The old iterations=0-only sweep would not exercise this proposal's reused buffers.
Only that sweep loop changes; no existing trace case is removed or weakened.

Standalone build commands after acquiring the parent study execution lock:

```sh
c++ -std=c++20 -O3 -DNDEBUG -I /absolute/clean-source/include \
  -DVERIFY_BASELINE verification_driver.cpp candidate.cpp baseline.cpp -o verify
./verify
c++ -std=c++20 -O3 -DNDEBUG -I /absolute/clean-source/include \
  verification_driver.cpp /absolute/clean-source/src/search/optimize.cpp -o baseline
c++ -std=c++20 -O3 -DNDEBUG -I /absolute/clean-source/include \
  verification_driver.cpp candidate.cpp -o candidate
```

Compile the same sources again with `-O1 -g -fsanitize=address,undefined
-fno-omit-frame-pointer` and run verify under the parent's sanitizer settings.
No aioi_core or BEAGLE link is required for this standalone optimizer comparator.
For allocation counts build separate probe binaries with `-DALLOCATION_PROBE`;
run one repetition separately from the timing series. Timed binaries omit both
VERIFY_BASELINE and ALLOCATION_PROBE so counting does not inflate savings.
The parent common harness may instead supply timing; use the complete trace
comparator independently in either case.

Register one warmup and seven alternating pairs with enough fixed repetitions
for at least roughly half a second per cell, based on baseline-only pilots.
Use finite-difference quadratic n=1/4/12, curved n=8, analytic n=4 and a larger
n=24 diagnostic. Retain function/iteration/work counts, exact result digest,
wall, CPU, RSS and allocation probes. Require the registered parent benefit and
regression gates. Retain small/no-gain controls and every failure.
Whole-inference pairs must use the same seed, inputs, evaluations, objective,
trace and final state, followed by required CMake/CTest/reference/sanitizer and
standing all-five refresh. A cheaper optimizer kernel is not proof of faster
likelihood evaluation or complete ML inference.
