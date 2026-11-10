# MAD rooting benchmarks

The [independent 108-family comparison](../../docs/mad_newton_independent_20261110.md)
records the Newton default decision, paired scores and linear wall-time plots.
The earlier reports retain [MAD versus GeneRax](../../docs/mad_rooting_comparison_20261110.md),
[traversal reuse](../../docs/mad_rooting_speed_20261110.md),
[Brent endpoint reuse](../../docs/mad_brent_speed_20261110.md), and the
[first Newton evaluation](../../docs/mad_newton_20261110.md).

The Python scripts are development tools. They require NumPy, SciPy, Matplotlib
and jsonschema. Use a Release build and an absent run directory for the
registered independent comparison. The runner selects explicit Brent on binaries
that support `--mad-branch-brent` and the historical Brent default on the
original experimental binary.

```sh
python benchmarks/mad_rooting/mad_newton_independent.py seal --work RUN --aioi AIOI
python benchmarks/mad_rooting/mad_newton_independent.py pilot --work RUN
python benchmarks/mad_rooting/mad_newton_independent.py primary --work RUN
python benchmarks/mad_rooting/mad_newton_independent.py fallback --work RUN
python benchmarks/mad_rooting/mad_newton_independent_readout.py --work RUN --output PLOTS
```

The earlier `mad_rooting_study.py` and `mad_speed_study.py` commands require the
historical binaries and input/result inventories named in their reports. New
runs seal their own environment and executable hashes. Published manifests
preserve historical hashes and use path placeholders for the original local
directories. The CSVs and summary JSON contain the plotted scientific and
runtime results. Raw command output is kept in the study SQLite archives.
