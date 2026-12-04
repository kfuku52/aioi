# Evaluate the booked prefix of a capped DTL root scan

During candidate refinement, a large ordinary undated DTL GTR+R4 search with an explicit evaluation ceiling can score the booked prefix of a root cursor through the existing directional table. The table marks the dependencies of the selected roots and computes only the requested root likelihoods. It retains native cursor order and the ordinary near-incumbent recheck. Short prefixes, complete scans, automatic evaluation limits, explicit memory limits and searches with a time ceiling follow their existing dispatch rules. The new near-full path requires at least four available workers, at least 8,192 booked roots and at least half the cursor.

## Actual prefix and full fixed-work timing

The registered simulation has 10,000 gene copies from 1,000 species and 768 DNA patterns. An isolated capture at evaluation 1,031,537 used the actual eighth root cursor and preserved the incoming ordinary cache. All 18,463 ordered prefix score pairs matched bit for bit, with one incumbent comparison eligible for the existing ordinary recheck. The closure required 28,460 directional joins. The separately timed diagnostic used 1.47 seconds wall and 5.03 seconds CPU for the subset, compared with 8.85 seconds wall and 8.76 seconds CPU for the ordinary scan in that capture. The full pilot used ordinary instrument-free Release builds and GNU process measurement across the same eight pinned cores within each pair.

| Booked roots and job | First arm | Process wall s | Process CPU s | Root-scoring phase s | GNU peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| 0, 134397509 | Baseline | 113.16 → 116.49 | 438.96 → 439.72 | 11.57 → 11.66 | 1871.21 → 1870.04 |
| 12,288, 134397508 | Candidate | 132.77 → 131.50 | 447.59 → 444.59 | 17.54 → 12.84 | 1873.18 → 1878.41 |
| 18,463, 134397507 | Baseline | 131.26 → 125.56 | 448.53 → 443.69 | 20.08 → 13.02 | 1870.39 → 1870.78 |
| 19,996, 134397510 | Candidate | 139.91 → 125.58 | 448.44 → 442.82 | 20.67 → 13.22 | 1871.17 → 1870.50 |

Values run from baseline to candidate. Every paired fit reached the same evaluation ceiling with the same attempted candidates, returned model, objective, tree, trace and independently verified result. The new counters distinguish computed root scores from directional joins. The 0-root case entered neither operation. The three active cases scored exactly 12,288, 18,463 and 19,996 root edges and used 22,292, 28,460 and 29,993 directional joins respectively. Full-process peak RSS was within 5.24 MiB. A late RSS snapshot grew by 93.24 MiB at search end in the middle case and decreased by about 2 MiB in the other two active cases. Post-verification snapshots also varied. Whole-wall differences arose alongside different selected-core activity. The reduced root-scoring phase and process CPU record the fixed-work improvement.

## Checked boundaries and time ceilings

GCC UBSan with libstdc++ assertions replayed the reconstructed eighth root cursor against every native prefix at 0, 1, 8,191, 8,192, 9,998, 9,999, 12,288, 18,463, 19,996 and 19,997 roots. The 19,998-root request returned no table and zero work. All valid prefix bits matched the full table in cursor order, and all 18,463 warm ordinary score bits matched. Both compiler Release builds passed 78/78 native CTests.

Separate eight-core guards used a 600-second wall ceiling and a 1,400-second CPU ceiling. Each retained enough headroom to reach 1,050,000 evaluations and 158,443 attempted root candidates. The new counters stayed zero and each pair reproduced the scientific output and trace. Process CPU was 450.27 → 449.94 seconds in the wall-ceiling pair and 451.51 → 450.82 seconds in the CPU-ceiling pair. The ordinary DTL recipient and solve counters varied as in repeated ordinary runs.

The integrated macOS Release/reference binary passed 111/111 CTests. The 560 fresh standing fits reproduced all scientific records of the preceding panel. The independent standing audit checked 1,120 RF values and every fit's command, output inventory and process peak RSS.

## Reproduction

Build the exact recorded baseline and candidate with the same native Release settings. Replay the frozen alignment, species tree, gene tree, mapping and argv on the recorded pinned physical CPUs. The receipt contains the dependency census, typed numerical checks, budget contracts, phase timings, process memory, co-load and standing verification. [Machine-readable receipt](dtl-capped-root-prefix-20261205.json.gz)
