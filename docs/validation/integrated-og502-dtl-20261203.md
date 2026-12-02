# Joint DTL inference on Triphyophyllum OG0000042

The starting topology and branch lengths came from IQ-TREE 3.1.4. The alignment contains 502 gene copies from 24 species, with 1,503 nucleotide columns or 501 translated columns. Each crossover uses eight distinct physical cores on one Shirokane node. Aioi uses adaptive radius-four SPR and stops after two low-gain unrestricted rounds. GeneRax runs eight local MPI ranks, completes its native radius schedule, and writes a final reconciliation. These algorithms have different stopping rules. [Run records, exact commands, CPU and memory, endpoint signatures and input hashes](integrated-og502-dtl-20261203.json.gz)

Elapsed seconds come from GNU time around each command. The common score combines an independently profiled sequence likelihood with the same fixed-rate Aioi DTL evaluation for every tree. Independent scores were reused only when both the complete Newick including lengths and the native substitution/reconciliation state or final GeneRax checkpoint matched the earlier verified endpoint. [Common-model scoring protocol](empirical-matrix-cache-20261203.md)

| Data / crossover | Node | Program | Wall s | Common score | Status |
|---|---|---|---:|---:|---|
| DNA / 1 | node-b9efa | GeneRax 2.1.3 | 195.37 | -154699.9223 | Native stop |
| DNA / 1 | node-b9efa | Aioi integrated | 174.93 | -154690.7612 | Native stop |
| DNA / 1 | node-b9efa | Aioi previous | 178.15 | -154690.7612 | Native stop |
| DNA / 2 | node-7dff8 | Aioi previous | 192.96 | -154690.7612 | Native stop |
| DNA / 2 | node-7dff8 | Aioi integrated | 188.59 | -154690.7612 | Native stop |
| DNA / 2 | node-7dff8 | GeneRax 2.1.3 | 282.24 | -154699.9223 | Native stop |
| AA / 3 | node-f0a71 | Aioi integrated | 403.75 | -80690.3045 | Native stop |
| AA / 3 | — | GeneRax 2.1.3 | — | — | started without a completed archive |
| AA / 3 | — | Aioi previous | — | — | no start receipt |
| AA / 4 | node-78718 | Aioi previous | 380.96 | -80690.3045 | Native stop |
| AA / 4 | — | GeneRax 2.1.3 | — | — | started without a completed archive |
| AA / 4 | — | Aioi integrated | — | — | no start receipt |

8/12 registered commands have complete archives at 2026-12-03T06:37:14+09:00. The four triplets use different execution orders. Only times from the same triplet form a matched comparison.

The remaining registered comparisons were closed at the December 3 weekly-usage stop (06:36:48 JST). Missing endpoints and interrupted processes carry no final likelihood or convergence claim.
