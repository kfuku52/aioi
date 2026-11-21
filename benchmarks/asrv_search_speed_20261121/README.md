# Codon likelihood and full-search timings

Run from the project root on macOS, with the matched-CDS Python environment.
Build both Release executables against the same pinned BEAGLE library and keep
their runtime library paths available. The replay script verifies the coding
alignment hashes and uses the archived input trees, starting rates and complete
search arguments. See the [selection and acceptance criteria](design.md).

```sh
python benchmarks/asrv_search_speed_20261121/replay_search.py --before "$baseline" --after "$candidate" --work "$scratch/pairs" --output "$results/paired.json"
python benchmarks/asrv_search_speed_20261121/replay_search.py --repeat-models --before "$baseline" --after "$candidate" --work "$scratch/repeats" --output "$results/replicates.json"
python benchmarks/asrv_search_speed_20261121/fixed_corpus.py "$baseline" "$candidate" "$results/fixed-corpus.json.gz"
```

Run each timing collection separately. Whole-process wall time includes startup.
The original macOS collector records user plus system CPU and peak RSS.
Returned partials retain the same scientific checks as successes. Each named
scientific field is hashed over sorted JSON, excluding the traceback timer.
A process killed at the wall deadline has no final scientific output to compare.

Use the existing five-method `benchmarks/generax/fair_compare.py` with each
actual binary, the same GeneRax binary and the default suite. Independently audit
each output using `benchmarks/generax/fair_compare_verify.py`. Only the
collector's exact-key, complete-inventory cache is eligible for reuse.

After both standing runs and the two timing panels, run
`python benchmarks/asrv_search_speed_20261121/summarize.py "$results" "$standing_before" "$standing_after"`
to regenerate the paired statistics, PNG and PDF. The plot uses the first run
per confirmation family. All observations contribute to the numerical summaries.
