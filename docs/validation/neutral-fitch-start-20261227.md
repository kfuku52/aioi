# Experimental neutral Fitch start, 27 December 2026

[neutral_fitch_start.cpp](../../benchmarks/streamed_spr/neutral_fitch_start.cpp)
produces one optional starting tree. Keep the original tree for comparison.
Run the full ML search separately to decide whether the new start helps.
Fitch scores count changes. They establish no likelihood or joint objective gain.

## Build and run

From the project root on macOS, set `CMAKE` to the CMake 3.31.8 executable and
`BEAGLE` to the local BEAGLE source at
`615c85312953c7febffc0d79b213d060e5302412`.

```sh
work=$(mktemp -d /private/tmp/aioi-fitch.XXXXXXXX)
b="$work/build"
src=benchmarks/streamed_spr/neutral_fitch_start.cpp
"$CMAKE" -S . -B "$b" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_STANDARD=20 \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
"$CMAKE" --build "$b" --target aioi_core --parallel 2
c++ -std=c++20 -Iinclude -fsyntax-only "$src"
c++ -std=c++20 -Iinclude -O3 -DNDEBUG "$src" "$b/libaioi_core.a" \
  "$b/lib/libhmsbeagle.1.dylib" -Wl,-rpath,"$b/lib" -o "$work/neutral_fitch_start"
"$work/neutral_fitch_start" --self-test
"$work/neutral_fitch_start" gene.nwk mapping.tsv alignment.fa dna 8 > start.nwk
```

Choose `dna` or `aa` and minimum gain `1` or `8`. Supply one rooted binary
gene tree with a finite nonnegative length on every nonroot branch, a
`gene<TAB>species` mapping and one unpartitioned aligned FASTA. Tip IDs must
match both files exactly. The public aioi parsers supply the state masks
including ambiguities and gaps. Their limits apply, including nesting depth
512 and rejection of wholly missing sequences. No species tree or truth file
is used. Species names are compared literally.

Check the exit status before using the output. Standard output contains one
bifurcating rooted Newick. Labels are quoted and branch lengths use
round-tripping decimals. Comments and input formatting are discarded.
Standard error reports tips, sites, centers scored, qualifying candidates and
swaps applied. Zero swaps preserves the input topology and lengths.

## One fixed-root batch

Consider every internal child `v` of a nonroot parent `p` whose edge
`p–v` has length in [0, 1e-6]. Write `a,b` for the children of `v`, `s`
for its sibling and `d` for the outside of `p`. Combine two Fitch sets by
intersection when nonempty and union otherwise. A bottom-up pass supplies
subtree sets. A top-down pass combines the sibling with the parent's outside
set. At the root each child's outside is simply the other child's subtree.

For every site, count empty intersections at the two pair joins and their
final join. Sum separately for `ab|sd`, `sb|ad` (exchange `a` and `s`) and
`as|bd` (exchange `b` and `s`). Costs within the four components cancel.
The cheaper alternative must strictly beat its rival and save at least the
requested number of changes over the input. Then require exact equality of
the outgoing child's and sibling's rooted species-labelled shapes. Intern
leaf species and unordered child-ID pairs, ignoring gene IDs and lengths.
A forbidden winner rules out the center.

Rank by decreasing gain, decreasing gap between the alternatives, then
increasing input preorder ID of `v`. Input child order therefore matters on
ties. Greedily reserve both endpoints of selected edges. Apply the recorded
child swaps with `aioi::apply_nni`, changing only the selected central lengths
to 0.01. Recheck tree connectivity, parent links, the root and its two sides,
and every node's species shape. No move crosses the root. All choices use the
same input tree. Their gains need not add up after the batch.

For N nodes and L sites the directional work is O(NL). Ordered maps and
ranking cost O(N log N) for fixed-size labels. Two 64-column buffers use
512 bytes per node, about 9.8 MiB for 19,999 nodes. The parsed alignment
separately holds eight bytes per tip per site, about 117 MiB at 10,000 × 1,536.
These are array sizes, excluding parser temporaries and container overhead.

## Local verification

The requested base was `250a9b8f`. This copy had no Git metadata to confirm
the revision. On arm64 macOS with Apple Clang 21.0.0 the fresh Release core
build succeeded with 100 warnings in existing code. The standalone syntax
check and link passed. The source also compiled cleanly with
`-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror`.

- The 14 self-test examples passed. For both actual NNIs, 358 per-site
  differences matched independent whole-tree Sankoff minimization with unit
  change costs. Checks include ambiguity, gaps, a partial second block, both
  swap directions, species exclusions, all ranking keys, incident edges,
  nested compatible swaps, quoted labels and reparsed lengths.
- All 60 CLI checks passed. The 17 successes covered both project example
  alignments, deterministic output, the exact edge cutoff and next larger
  double, extreme finite lengths and depth 512. The 29 input errors, 13
  unsupported invocations and one depth-limit rejection left stdout empty.
- A separate temporary check rescored both alternatives from scratch by
  whole-tree Fitch traversal on 72 generated binary trees and 80 ladders
  (5–12 tips, both alphabets and thresholds). All 152 output trees and
  count lines matched, covering 700 centers, 105 candidates and 98 swaps.

Instrumenting just the executable at `-O1` against the ordinary core caused
an ASan container-overflow report in vector growth inside `aioi::postorder`
during the self-test (exit 134). For consistent instrumentation I repeated
the fresh Release build with `-DAIOI_ENABLE_SANITIZERS=ON` and
`-DCMAKE_CXX_FLAGS=-fno-sanitize-recover=all`. The core and BEAGLE build
produced the same 100 compiler warnings. With those libraries and
`-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer`
on the tool, all three checks above passed at both `-O1` and `-O3 -DNDEBUG`
without sanitizer diagnostics. No sanitizer checks were disabled.

This validation covers preprocessing only. The repository test suite,
10,000-tip trials, standing comparison and full ML evaluation are outside
this run. No timing or accuracy claim is made.
