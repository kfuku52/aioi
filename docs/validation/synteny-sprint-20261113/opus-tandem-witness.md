# Paired slot-exchange witness: interpretation

## What can be concluded
- **The pre-registered rejection applies.** Unconditional identification of focal-copy history from neighborhood data alone is rejected.
  - In all 48 pairs, the observations are identical: neighbor FASTA, loci, mapping and context hashes.
  - In both histories the baseline asserts the same four links, yet the truth is opposite.
  - That is a constructive existence proof, not a statistical result.
- **Any rule that sees only the neighborhood is capped at chance on these pairs.** A deterministic rule must give identical output for both members, so at most one of the two is right, or it abstains on both.
- **The unique-positive-anchor filter behaves exactly as this predicts.**
  - When the only anchor is a duplicated tandem copy, it abstains on both histories, removing 48 true and 48 false links. That is symmetric, with no information gain.
  - With redundant support, it keeps both the true and the false call.
  - Redundancy and anchor uniqueness alter how much evidence is visible. They cannot recover a slot-to-origin correspondence that the neighborhood does not encode.
- **The general point:** synteny identifies positional orthology (the physical slot), while the truth here tracks lineage of origin. When the coding segment moves between slots without the flanks moving, the two targets come apart by construction.

## How the equivalence could be broken
**From the focal sequence itself:**
- After an exchange, B's slot-1 coding sequence is phylogenetically closest to A's copy 2.
- A focal gene tree that disagrees with the slot assignment flags the exchange.
- **This works only if:**
  - copy divergence before the species split clearly exceeds divergence since the split;
  - there has been no later homogenisation between copies;
  - partial exchanges (conversion tracts, which give mosaic sequences) are handled with breakpoint-aware gene trees.
- Breakpoints that extend into UTRs or flanks would add direct junction evidence.
- Even then, the result is a conflict signal. Deciding which copy-assignment is "correct" still requires defining the target in advance: slot or origin.

**From external chronology:**
- An observation of the state before the exchange, for example:
  - an outgroup, plus a close relative of B lacking the exchange, which places it on B's branch;
  - time-series or ancestral samples;
  - population tract-length dating, if recombination data exist.

## Why the construction estimates neither prevalence nor empirical precision
- **The exchange frequency was set by design.** Pairs are 50/50 exchange/no-exchange, and the four layouts appear equally (12 seeds each). Neither reflects how often reciprocal exchange or ohnolog conversion happens in nature, nor how often single-anchor or redundant layouts occur.
- **The parameters were fixed choices.** Neighbor divergence (20/200), a recent identical tandem duplicate, and one DIAMOND/clustering configuration do not represent the real distributions.
- **Empirical precision depends on two unknowns:**
  - the prevalence of exchanges among the pairs that get called;
  - the layout mix in real genomes.

  Neither is observed here, and the counts of true and false links removed or kept reflect only the constructed pairing.
- **What it does provide:** a worst-case bound on the exchange subpopulation, namely that neighborhood-only rules sit at chance there. It also gives a reason to report exchange or conversion as a residual, non-identifiable risk. It does not give a precision estimate.
