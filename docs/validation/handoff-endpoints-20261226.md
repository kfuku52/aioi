# All six 10,000-tip DTLX searches finished normally

26 December 2026 JST · aioi 0.1.62-dev · [Endpoint receipt](handoff-endpoints-20261226.json) · [25 December Linux report](handoff-linux-20261225.md#searches-without-an-internal-wall-limit)

**6/6 normal exits (code 0), 0 missing, 0 failed, 0 partial and 0 timeouts.**
The three X1-A AA searches still running at the previous cutoff finished by
04:10:07 JST. The three X1-B DNA results are unchanged. All six stopped on
[`free-rate-small-continuous-gain`](../file_formats.md#model-and-starting-tree-optimization)
after a completed candidate check and a continuous gain of at most
0.001 nat. This does not prove convergence.

## Final results

The three builds returned identical results within each case. J is the
sequence log likelihood plus the log of the summed reconciliation
likelihood, with zero prior contribution. Raw unrooted Robinson–Foulds
distances compare the result to truth first, then to the start.
Start-to-truth RF was 128 for DNA and 122 for AA.

| Case | Sites / patterns | Rounds | Evaluations | Final J | RF truth / start |
| --- | ---: | ---: | ---: | ---: | ---: |
| X1-B DNA · GTR+R4 | 1,536 / 1,536 | 17 | 2,415,356,086 | -6647158.920293257 | 4 / 132 |
| X1-A AA · LG+R4 | 768 / 768 | 22 | 2,816,357,933 | -4208431.180388484 | 16 / 138 |

## Time and memory

Each GCC 13.2 Release build ran once per case without warm-up on Shirokane.
Jobs used eight pinned physical cores and eight aioi threads on different
shared Intel Xeon 6966P-C hosts. Load varied, so these observations give
no paired speed ratio or causal estimate.

| Case | Build | Job | Wall s | CPU s | Peak RSS KiB | Model fit s | SPR midpoint s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| DNA | base | 137194867.1 | 4,238.94 | 19,975.08 | 12,055,436 | 234.99 | 2,930.05 |
| DNA | `two` | 137194867.2 | 3,864.31 | 12,843.88 | 12,118,748 | 374.49 | 2,335.26 |
| DNA | production | 137205737.1 | 3,085.42 | 11,626.51 | 12,042,232 | 262.59 | 1,729.88 |
| AA | base | 137194867.3 | 31,162.99 | 146,147.00 | 15,799,768 | 401.95 | 28,783.51 |
| AA | `two` | 137194867.4 | 18,716.09 | 83,172.72 | 15,751,432 | 392.23 | 16,577.08 |
| AA | production | 137205737.2 | 21,112.66 | 90,220.27 | 15,743,672 | 324.66 | 18,728.30 |

GNU time measured wall through exit and CPU as user plus system time.
The last two columns are inclusive `sequence_parameter_fit` and
`spr_midpoint_scoring` times. Phases can overlap and should not be added.

* On **GTR+R4**, production used 1,153.52 s less wall time (27.21%) and
  41.79% less CPU than base. Its wall time was 778.89 s below `two`.
* On **LG+R4**, production used 10,050.33 s less wall time (32.25%) and
  38.27% less CPU than base. **The intermediate `two` was fastest.**
  Production took 2,396.57 s longer despite spending 67.58 s less on model
  fitting. SPR midpoint scoring dominated both runs and took 2,151.22 s
  longer in production.

## Lineage and command

The [Linux builds](handoff-linux-20261225.md#builds-and-reproduction) start
at `50fe0158`. Array `natural` used base and the pre-sync intermediate
`two` (wide SPR certificates, then positive-transfer η replay).
Array `natfit` used production `0e412dae`, which adds
[worker synchronization](handoff-worker-sync-20261225.md) and FreeRate
fit reuse. Binary SHA-256 values matched the earlier `two` and `stable`
arms. Prefixes are `57b31d77613f` (base), `f9019f6ef8ae` (`two`) and
`e0afa350f0c9` (production).

Each [ungapped input](refine-linux-20261225.md#inputs-and-measurement)
has 10,000 genes in 1,000 species. Use `large-x1-b-dna` with `dna` and
`GTR+R4` or `large-x1-a-aa` with `aa` and `LG+R4` for DIR, TYPE and MODEL.
BIN is `runtime/plain` for base and the respective `runtime/probe` otherwise.
Each run used a fresh `ml` directory. The external timeout was 169,200 s
and Grid Engine `h_rt` was `47:55:00`. All omitted `--max-wall-seconds`,
so no timed η handoff applied.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$BIN" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX \
  --parameter-mode ml --threads 8 --seed 0 --root-search all \
  --root-support off --traceback-mode off --topology-moves spr \
  --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
  --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations 1000000000000 --max-rounds 100000 \
  --profile-timing ml/timing.json --prefix ml/aioi \
  --progress-log ml/progress.jsonl --progress-interval 10 --freerate-scale-step off
```

## Evidence checks

The Linux audit checked every input and output inventory, compared CLI
stdout with `run.json` and independently recomputed both RF distances.
All six final reconciliation checks gave `final_diff = 0` (tolerance 10⁻⁶).
The following SHA-256 digests matched in full across builds within each
case. Only prefixes are shown.

| Case | Tree | Trace | Model | Search | Scores | Reconciliation state |
| --- | --- | --- | --- | --- | --- | --- |
| DNA | `a0141451d9d9` | `454d734af838` | `aa797520f06a` | `e92606fb767d` | `55641a6f9e57` | `11cdbc00e372` |
| AA | `0dd3af4f2bab` | `9d4aea5fb68a` | `495279242f29` | `e3268965eadf` | `3ac663fbcc86` | `a8fece909ccd` |

`trace` hashes the complete raw `aioi.search.jsonl` file. Identical bytes
also imply identical normalized search traces in the same order.
`scientific.search` is a separate digest. The model includes FreeRate
category rates and weights. The reconciliation state includes duplication,
transfer, loss and η.

The verified input archive SHA-256 was
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
All 30 file hashes, including the ten X1 files, matched the
[original inventory](handoff-linux-20261225.json). Its ordered lines with
trailing LF reproduce the matched arms' `data` digest (prefix `2120d1def46b`).
The 32,208-byte endpoint receipt has SHA-256
`cc6b25292187c2ee2b422d1eb491dd9a06778d71be70bf307703851df9d6a404`.
These results update only the six independent searches. See the separate
[integrated verification](handoff-final-20261225.md) and
[five-method JC comparison](../five_method_comparison.md).
