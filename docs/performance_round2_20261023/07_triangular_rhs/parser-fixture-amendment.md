# P07 fixture correction before timing

The first execution attempt (`first-commands.json`, `first-run.log`) successfully
built both drivers, the candidate object and all eight public-test overlays. Its
baseline verification stopped at the 1000-species comb because that fixture's
Newick spelling exceeds the M0 parser's nesting ceiling of 512. No P07 timings or
allocation measurements ran in that attempt. Retain this failed verification in
the study's failure inventory; its partial score trace is not a completed pass.

Before any timing, the harness was corrected to explicitly check that parser
boundary and then construct the large comb through public `Tree`/`Node` objects
for solver coverage. Both variants use the same node layout. All valid parsed
fixtures, the seven fixed timing cells, production patch and adoption gates are
unchanged. The prior driver and hash are preserved in
`first-parser-failure-source/`; corrected hashes are in
`parser-fixture-amendment.json`. The completed first timing series will be labeled
`first-corrected` to avoid overwriting any failed-attempt evidence.
