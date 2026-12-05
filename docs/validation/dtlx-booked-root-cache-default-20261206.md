# Directional cache capacity for booked fixed-eta DTLX root sweeps

For fixed-parameter, constant-undated DTLX with positive fixed eta and GTR+R4, the default directional cache can grow to 256 MiB and 16,384 entries during a fully funded root sweep. The CLI scope is an explicitly rooted binary input with 10,000 gene copies and 1,000 species, fixed branches, all-root search and default incoming cache settings. The evaluation allowance must cover the initial score and the root candidates. The search checks the actual remaining allowance again before each incumbent sweep. Short sweeps use the ordinary 128 MiB and 8,192 entries. An explicit root-cache option or application memory plan continues to determine its own limit.

## Matched capacity measurements

The existing 128 and 256 MiB options were compared through the actual fixed-parameter CLI on two signed 10,000-copy DNA families. Simulation A completed one matched order in job 134442485. Simulation B completed two quiet matched orders in job 134473092 on one pinned physical core. Every pair matched the returned tree, model, final score and independent verification at 19,998 charges. Separate direct root replays covered Simulation A, B and C. [Capacity measurements](dtlx-root-cache-capacity-20261205.md)

| Family and order | GNU wall 128 → 256 MiB, s | GNU peak RSS increase, MiB |
| --- | ---: | ---: |
| A, 128 first | 264.81 → 54.41 | 90.00 |
| B, 128 first | 132.46 → 55.50 | 85.50 |
| B, 256 first | 133.41 → 55.33 | 85.50 |

## Native default and budget controls

The exact native product patch passed 78 Release CTests in job 134474755. On Simulation B, omitting the option matched explicit 256 MiB and both previously signed 256 MiB arms. All 19,997 root scores were accounted for in 19,998 charges. Cache and solver work, trace, tree, fitted coefficients and independently verified objective of −2,844,296.2355803153 matched. A 19,997-charge prefix used the ordinary 128 MiB and scored 19,996 roots before the next placement was refused.

The separate 20,030-charge comparison scored the full root sweep and 32 original NNI proposals. The omitted option and explicit 128 MiB matched all 32 move IDs and their six binary64 score components, next refused proposal, terminal tree, search trace and independent verification. The capacity-dependent cache work differed as expected. A 5 GiB application memory plan used the planned 187,906,048-byte directional limit and returned a verified partial at 941 charges under its 22-second search wall ceiling.

A first setup loaded an archived core library that lacked the current bundled private capability. The test stage stopped before any timed arm. The completed native job verified both matching runtime library hashes. [Machine-readable evidence](dtlx-booked-root-cache-default-20261206.json.gz)

Job 134475832 applied the patch to the current production source containing the parallel final-diagnostics change and used the matching bundled BEAGLE libraries. On the clean Simulation B CLI the omitted default reproduced the verified 256 MiB result, all 19,998 charges and the exact cache work and independently verified inference. GNU wall was 55.91 seconds and peak RSS was 2,388,308 KiB in this absolute run. [Machine-readable evidence](dtlx-booked-root-cache-default-20261206.json.gz)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](dtlx-booked-root-cache-default-20261206.json.gz)
