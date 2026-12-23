# Conditional background for one represented species

For a latent clade of size n, sample an ordered child size i and let
j = n − i. Choose i labels uniformly and forget the order. Define
T(n) = (2n − 3)!! with T(1) = 1. The following size probabilities
describe different shapes of the duplication tree before X.

| Model | Ordered size probability |
| --- | --- |
| uniform_labelled | choose(n,i) T(i) T(j) / (2 T(n)) |
| harmonic_split | n / (2 i j H(n−1)), with H the harmonic sum |
| uniform_split | 1 / (n−1) |

The probability of the particular unordered split equals twice its
size probability divided by choose(n,i). This applies to **every raw
join**, including the latent split inside each X1 rotation. The same
[marked inside calculation](root-mixture-20261223.md) then sums
over histories and roots for each eta and background. We give the
three backgrounds equal weight before observing the tree. Each model
is conditioned on copy count. It describes a topology distribution
without assigning DTL events or measuring duplication time.

The [driver](../../benchmarks/generax/copy_background.py) checked all
945 latent labelled six-tip trees, their X histories and 11 eta values.
Every model normalized to one. All 105 unrooted trees with two input
rootings matched independent calculation within 1e-8 for marginalized
log probability, eta weights, model weights and mean X.

On 32 copies we generated 100 trees per cell and scored the observed
post-X topology. The two eta settings share latent trees. Each entry
compares the DTL root average to the three-background average. Absolute
error is measured against the realized number of blocks in each family.

| Generating background | Eta | Mean true X | Mean estimate | Mean absolute error |
| --- | ---: | ---: | ---: | ---: |
| Uniform labelled | 0 | 0 | 4.042 → 4.084 | 4.042 → 4.084 |
| Harmonic | 0 | 0 | 5.247 → 4.288 | 5.247 → 4.288 |
| Uniform split | 0 | 0 | 6.180 → 3.663 | 6.180 → 3.663 |
| Uniform labelled | 0.4 | 7.45 | 4.506 → 4.269 | 3.074 → 3.233 |
| Harmonic | 0.4 | 6.72 | 5.342 → 4.336 | 2.356 → 2.557 |
| Uniform split | 0.4 | 6.50 | 5.865 → 3.873 | 1.753 → 2.729 |

With the archived OG0000035 GTR+R4 tree the DTL root average was
247.296 and the shape average 242.814. The harmonic model received
0.993 of the weight. The mean eta remained 0.963. The reduction in
some negative controls comes at a cost in positive controls. The
diagnostic is opt-in and cannot identify the biological cause of X.

```sh
python3 benchmarks/generax/copy_background.py --aioi build/aioi --directory shape-check
```
