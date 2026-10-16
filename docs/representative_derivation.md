# A0: partially marginalized representative derivations

A0 defined and independently verified the discrete representation for native
traceback. Its Python code remains development-only mathematical reference.
[A1 native DL derivations](dl_representative_derivation.md) now implements the
undated DL subset and populates the latent/representative fields when explicitly
requested. Summed likelihood, parameter fitting and topology search are unchanged.
The reference results below retain their original A0 scope and limits.

## Representation and measurement

The representative is the maximum-weight **partially marginalized derivation**:
an origin state, surviving-lineage event path, ordered observed-child label
assignment at each binary source, and a particular nonoverlapping X1 channel
history. Each entirely nonobserved side tree remains integrated in E. Its
probability is not replaced by one loss or one specific hidden complete tree.
The output must declare `selection.method=viterbi_derivation` and this
representation/measurement version. This is neither full physical R MAP nor
H's marginal MAP, and not a posterior sample.

Discrete label assignments remain separate source alternatives. For example,
the two ordered duplication assignments have weights pD*r(U,V)*Ue*Ve each,
not a single maximum source with their summed coefficient 2pD. The local
inverse-binomial factor r from AIOI_SPEC §3.4 is applied at every binary source
exactly once; it is not applied to single-surviving-lineage propagation or
again at the final root. A different grouping of symmetric assignments would
define a different representative rule and must be versioned, not substituted.

The existing likelihood still sums all these alternatives and all H,R,X
histories. Representative weight and summed reconciliation weight are separate
fields; neither is used to replace the inference objective.

## Hidden paths: finite optimum without a history-count cutoff

Expand A_E into event-labelled arcs:

- Hidden duplication: each ordered surviving child gives e→e weight pD*Ee.
- Transfer with nonobserved recipient: e→e weight pT*Ef/Ne for each f.
- Transfer with nonobserved donor: e→f weight pT*Ee/Ne.
- Speciation with one nonobserved child: e→child weight pS*E_sibling.

Arc weights sum to the specified A_E. Terminal leaf detection and binary
D/T/S assignments supply labelled terminal sources. Sum-product computes
`(I-A_E)^-1 source`; max-product chooses a single labelled path and source.
It must not select the largest entry of this summed inverse/inside vector.

For a nonnegative A_E with spectral radius <1, every directed cycle has
product <1: the cycle's weight repeated k times contributes to a diagonal
entry of A_E^(k*length), giving the corresponding lower bound on spectral
radius. Each event-specific cycle is no heavier than its aggregated cycle.
Removing a repeated positive cycle strictly increases path weight. Therefore
some optimum is a simple path with at most n−1 hidden transitions. This is a
proved bound on a maximum path, **not** a truncation of the summed likelihood.

The reference verifies subcriticality with a positive weighted-norm witness
`h=(I-A)^-1 1`, checking h>0 and max_i (Ah)_i/h_i<1. It separately certifies
the mean offspring matrix. The native implementation must reuse/check the
actual model's numerical certificates, retain underflow-safe weights, and
provide a deterministic, recorded tie rule. Uncertified cases cannot silently
switch model, history representation or event-count limit.

## X1 and origin

Use max-product over the exact inverse X1 recurrence with a provenance
backpointer per term, including the latent eligible-child denominator.
Consumed blocks use raw B internally and must not receive X again. The
forward oracle retains distinct channel histories even when they produce the
same G; it does not maximize a previously summed K(G|H).

Origin weights q are applied before selecting the representative state.
Ascertainment division uses the same Z_C as the summed model; it does not
change selection at fixed parameters. H and G keep separate namespaces and
the same observed leaf identities. H does not inherit G's substitution lengths.
Output X blocks record adjacent consumed nodes, A/B/C boundary mappings and
the actual local resolution, rather than eta-based locations or ILS labels.

## Executed reference and future native gate

`reference/verify_representative_derivation.py` uses standard-library exact
Fractions. It checks three configurations with actual undated event equations:
one-species DL with loss, two-species complete-observation DL, and two-species
sampled DTL with sibling recipients. The chosen E values satisfy their fixed
point equations exactly and the offspring/hidden matrices are certified.

The max hidden solver is checked against independent DFS of every simple state
path and each event source. Forward H/X-history enumeration is independently
compared with both sum and max inverse recurrences for 1–5 labelled leaves,
four eta values, and paralog mappings: **60 process/size/eta conditions and
1,500 topology conditions**. The reference also rejects a unit-weight cycle
and demonstrates that the highest summed origin state may not contain the
largest representative derivation. These are local algebraic checks, not
production precision, biological calibration or scalability evidence.

```sh
python reference/verify_representative_derivation.py --max-leaves 5 \
  --output docs/validation/representative-derivation-A0.json
```

CTest registers `representative_derivation_reference` only with
`AIOI_ENABLE_REFERENCE_TESTS=ON`. It is never called from the native CLI or a
normal build. At A0, A1–A4 remained native event decomposition/backpointers,
fresh independent re-scoring of emitted derivations, saved-state fidelity,
numerical/tie/certificate boundaries, output rollback and resource limits.
A1 now passes the undated DL decomposition/replay gates; its linked readout
identifies remaining DTL/X1, saved-state, output and scaling gates.
Dated reconstruction, posterior sampling and expected-event maps are separate
future work. No representative events or probabilities are faked meanwhile.

## File-only interoperability scope amendment

The user's 2026-10-14 instruction authorizes a separate generic nwkit draw
consumer of the common file contract. aioi remains C++20/CMake, with no Python,
Rust, Node or nwkit build/runtime dependency or binding. Its future producer
writes generic result files; nwkit does not call aioi_core or refit a saved run.
The downloaded original specification bundle and its manifest are unchanged.
Schema copies live outside that bundle. See `schemas/reconciliation_document.schema.json`
and the shared-contract manifest for the synchronized schema version/hashes.
