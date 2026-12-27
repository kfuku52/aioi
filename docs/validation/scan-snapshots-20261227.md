# Scan snapshots, 2026-12-27

Review `benchmarks/streamed_spr/incumbent_snapshots.patch` and
`docs/validation/scan-snapshots-20261227.md`. Benchmark only, Aioi 0.1.65-dev.
Supplied a8defb4b with 558ea0fb experiments, no Git metadata in this copy.

## Reproduce from the project root

Start in a clean private checkout or extracted `git archive` with all three
patches. Set absolute paths for `TMPDIR` outside the project, `CMAKE_BIN`
containing CMake and CTest 3.31.8, and `BEAGLE_SRC` pointing to BEAGLE
615c85312953c7febffc0d79b213d060e5302412.
Repeat without the incumbent patch for the two controls.

```sh
set -eu
unset AIOI_BENCH_SNAPSHOTS
umask 077
export PATH="${CMAKE_BIN:?}:$PATH"
: "${BEAGLE_SRC:?}"
tmp=$(cd "${TMPDIR:?}" && pwd -P)
case "$tmp/" in "$(pwd -P)/"*) exit 1;; esac
T=$(mktemp -d "$tmp/aioi-check.XXXXXXXX")
for s in clean guarded; do
  cp -R . "$T/$s"
  (
    cd "$T/$s"
    apply_bench() {
      patchfile="benchmarks/streamed_spr/$1.patch"
      git apply --check "$patchfile"
      git apply "$patchfile"
    }
    if test "$s" = guarded; then
      apply_bench nni_before_global
      apply_bench nni_gain_guard
    fi
    apply_bench incumbent_snapshots
  )
  cmake -S "$T/$s" -B "$T/build-$s" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE_SRC"
  cmake --build "$T/build-$s" --parallel 3
  ctest --test-dir "$T/build-$s" --output-on-failure
done
```

Repeat for guarded and aa/LG+R4 in fresh directories. For collection use
matching inputs and one new result/<index>.snapshots.jsonl per process.

```sh
s=clean
E=$PWD/examples
D=$T/$s-dna/result
mkdir -p "$D"
set -- "$T/build-$s/aioi" infer --species-tree "$E/species.nwk" \
  --gene-tree "$E/initial_gene.nwk" --alignment "$E/family.dna.fasta" \
  --mapping "$E/gene_to_species.tsv" --datatype dna --model GTR+R4 \
  --threads 8 --root-search all --x-rate auto --reconciliation DTLX \
  --parameter-mode ml --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off \
  --max-rounds 100000 --max-evaluations 1000000000000 --max-wall-seconds 14400
"$@" --prefix "$D/0"
AIOI_BENCH_SNAPSHOTS="$D/1.snapshots.jsonl" "$@" --prefix "$D/1"
cmp "$D/0.gene_tree.nwk" "$D/1.gene_tree.nwk"
cmp "$D/0.search.jsonl" "$D/1.search.jsonl"
python3 - "$D" <<'PY'
import json, pathlib, sys
def data(i, ext):
    return (pathlib.Path(sys.argv[1]) / (str(i)+'.'+ext)).read_text()
a,b = [json.loads(data(i,'run.json')) for i in (0,1)]
for k in ('search','search_budget','scores','model'):
    assert a[k] == b[k]
t = list(map(json.loads,data(1,'search.jsonl').splitlines()))
s = list(map(json.loads,data(1,'snapshots.jsonl').splitlines()))
for i,x in enumerate(s[:-1],1):
    assert x['order']==i and x['elapsed_seconds']<=s[i]['elapsed_seconds']
    assert x['evaluation']<=s[i]['evaluation']
    assert dict(x['trace'],evaluation=x['evaluation'])==t[x['trace_line']-1]
    assert x['objective']==x['trace']['objective']
assert s[-1]['stage']=='verified' and s[-1]['newick']+'\n'==data(1,'gene_tree.nwk')
assert s[-1]['objective']==b['scores']['objective_value']
PY
```

## What to compare

- The observer reads the committed search result synchronously after the
  initial, root, NNI, SPR, batch or spr-broaden trace, before refits.
  Handoffs and positive-eta-start-best record the selected state. Restart
  moves can affect search counts. No trial, probe or private restart trees.
- `order` and public `trace_line` are 1-based. `stage` identifies the search.
  `evaluation` is cumulative. Only dtlx_main adds prior boundary and
  handoff work to `trace.evaluation`. Example DNA main starts at local 1,
  cumulative 7314, line 15. The extra verified row has null trace and
  line after independent verification outside the search cap.
- `objective` is J (null if nonfinite). `newick` uses the final rooted
  formatter with quoted tips, doubled apostrophes and 17-digit lengths.
  For stock `aioi evaluate --parameter-mode fixed` use matching inputs, this
  tree, model, dtl as --dtl-parameters JSON, eta as --x-rate fixed:VALUE
  and raw comma lists for --free-rate-rates, --free-rate-weights and
  GTR --frequencies and --exchangeabilities (keys use underscores).
- Keep the trillion ceiling. The NNI probe needs about 800M remaining
  at 10k tips. A 400M cap disables it. Within common coverage take the
  last order at or below each work threshold and separately each elapsed
  threshold. Pair RF on identical tips and rooting convention, rescore
  under one preselected model. No backfill, exact crossing J, intermediate
  continuous fits or restart state.
- `elapsed_seconds` samples the analysis monotonic wall clock before
  writing. Logging can shift deadlines including the default 97.5% boundary.
  Exclude diagnostic runs from speed measurements. Unset/empty means no I/O.
  Exclusive create, flush per row, warn and stop recording at 1 GiB or
  write failure. Reject partial files, missing verified rows or trace mismatch.

## Validation

Darwin arm64, AppleClang 21.0.0, CMake/CTest 3.31.8. Both stacks passed
git apply including reverse and patch -C -p1 -F0. CTest 88/88 each in
four fresh builds, zero skipped. Build warnings (mainly conversions and
shadowing) stayed at 100 stock, 99 guarded. Concurrent timings preliminary.

Each stack matched its control and recording-off run on ten small cases.
Identical tree and trace bytes, exit, search, search_budget, scores, model
and 105 warnings per set. 383811 evaluations, 317 trace lines, 92 rows
including 25 broadens, two SPR batches, three NNI and two root moves.
856 predecessor checks at trace evaluations and neighbors passed. Checked
tip sets, 2n-2 lengths, offsets, event coverage and final bytes. All 184
fixed replays round-tripped with max |delta J| 1.82e-12.

| Example | Evaluations | J | Rows | Search s off/on, clean |
|---|---:|---:|---:|---:|
| DNA | 18816 | -117.69960917909744 | 7 | 0.264/0.111 |
| AA | 9948 | -44.48874906989135 | 7 | 0.088/0.155 |

Additional cases used DNA unless specified. Rename A1 to `A'1,(:[q])"\z`
(quote and double apostrophe in Newick), or start at `((C1,D1),((A2,B1),A1));`
with 0.1 edges, or cap at 6000 (exit 6 at 6000). Force
--dtlx-boundary-wall-fraction 1e-12 on both examples and on
tests/fixtures/seed_eta/{species.nwk,start.nwk,mapping.tsv,gain.fa}
with --frequencies .25,.25,.25,.25. Use batch.nwk for both trees with
batch.tsv and batch.fa from tests/integration/analysis_contract.cmake
as written and with each sequence repeated 16 times.

Both rejected existing files, symlinks and missing parents (5). A 2500-byte
file limit with SIGXFSZ ignored warned once and preserved J/work. An extra
guarded spr_stream_tests.cpp run bound options.benchmark_snapshot inside
adaptive_nni to save line, work, J and tree for post-search rescoring.
Original assertions and 38 observations passed at 64 and 4096 tips,
including trigger, interruption and rollback. No probe trees.

## Scale checks

Run `python3 benchmarks/streamed_spr/complex_10k.py --out "$T/panels"`
(Python 3.14.7, NumPy 2.5.3). For skew-{dna,aa} use species.nwk,
start.nwk, mapping.tsv and alignment.fa with each sequence sliced
`[::192]` DNA or `[::96]` AA (8 sites, 10000 tips, 1000 species).
Use fresh prefixes and handle budget exit 6 explicitly before comparing.

The guarded LG ledger check used --max-evaluations 512 --root-support off
--support-draws 0. At the default boundary both runs matched exactly
(384 + 128, J -83949.71243129997, 3 rows). Repeating with fraction 1e-12
gave identical tree bytes, search, model and J -83021.26995130428 at 512.
Trace bytes and stage budgets differed. The 12 s handoff window admitted
7 rate trials off and 8 on, moving handoff and main start from 27/28 to
28/29. The five observations matched their own trace and verified result.
These are ledger tests only, no topology candidates.
All eight protein observations round-tripped through the stock evaluator
with max |delta J| 2.92e-11. Each run had 1005 application warnings,
mostly complete detection per species.

The extra spaced DNA control with the trillion ceiling and --max-rounds 10
was unfinished at interruption. This report excludes it and its recording
check. The parent handles full-length matched RF, common-model comparisons
and integrated review.
