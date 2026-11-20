# Native model qualification

Keep the ordinary search and default root model fixed at 158c5398. For native
DNA UNREST, reuse all 660 predefined cases, identical fixed unrooted trees,
edge midpoints and alignment bytes from unrest_root_20261120. Compare sequence
and joint root accuracy and per-edge likelihoods against the archived IQ-TREE
profile. Retain every incomplete or missing case. An optimized likelihood
difference can reflect different local optima. Verify fixed fitted Q separately
using independent exponentiation and pruning. Record actual cost and coverage.
Protein NQ.PFAM is fixed and receives a separate numerical test. Check codon
stationarity, detailed balance, sparse exchange graph, rate scaling and
likelihood with independent pruning, including ambiguous observations.
These additions are opt-in. No improvement threshold or default promotion.
