# P01 — borrow root partials instead of copying

Baseline: published commit 2814e623f442e142275b6ba9ccd88cc2b7c87614.

Decision: reject before implementation/timing. The presumed bulk copy is absent.

`src/sequence/likelihood.cpp:373` declares `native_partials`, `native_scales`, and `native_matrices` as `std::vector<std::span<double>>`. At line 867, `const auto values=...` and `scales=...` copy two spans, not the underlying arrays. Their ownership remains in the three `std::vector<double>` slabs at line 372. Thus replacing the locals with const references cannot remove allocations or partial-buffer copies. The shared root path already borrows the same numeric storage populated by `prepare_native`.

The shared path only activates for cached families with at least 1000 taxa. It does not affect the standing small-input five-method suite; a small benchmark could not demonstrate this proposed benefit.

Ownership/numeric inspection: `prepare_native` completes before the spans are obtained. The root reduction only reads substitution values, both spans, and pattern weights; no mutation or workspace release occurs until it returns or the exception guard unwinds. Existing value spans are safe and preserve arithmetic. A const-reference local is also safe in that scope, but introduces no justified performance change.

No source edits, builds, measurements, or benchmark speed claims were made. The benchmark-performance skill was read. If a later genuine shared-root change is evaluated, use balanced and comb >=1000-taxon DNA JC/GTR+G4+I inputs, warmups and at least seven alternating same-host process pairs, frozen input/binary/library hashes, exact returned-bit comparison and branch-edit sequences, plus fresh BEAGLE/reference checks. Measure inner root evaluation separately from cold pruning/whole inference, wall/CPU/peak RSS and allocation counts. Current P01 has no reason to proceed to that gate.
