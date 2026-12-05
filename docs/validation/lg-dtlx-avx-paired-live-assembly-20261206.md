# Paired live scalar and AVX assembly in LG+R4 branch profiling

Both native D/E sweeps met the assembly-level timing gate. Scalar and AVX assembled the same live inputs at all 39,996 branch coordinates. The five output buffers matched bit for bit. The scalar result drove ordinary DTLX search, which retained the signed verified endpoints with 396,136 and 389,281 evaluations and 19,997 and 19,998 branch updates respectively.

| Family | Scalar first, CPU µs saved per profile | AVX first, CPU µs saved per profile | Pooled CPU µs saved per profile | First-position CPU µs saved | Lowest 95% lower bound, µs | Assembly CPU s saved per sweep | Assembly wall s saved per sweep |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| D | 172.813 | 167.511 | 170.162 | 169.182 | 168.292 | 3.403 | 3.433 |
| E | 163.331 | 157.341 | 160.336 | 159.708 | 158.753 | 3.206 | 3.235 |

Job 134496960 used GCC 13.2 with the pinned BEAGLE runtime on HC014. Each profile used the same live inside and outside rows, model bases, masks and representatives for both calls. Order was balanced and output banks were assigned independently. The first-position contrast uses calls made before the paired kernel could warm the inputs. The table takes the lowest lower bound across the pooled and first-position results using the three registered contiguous block sizes. The boundary was 29.603 µs per profile, equivalent to 0.592 seconds across 19,998 profiles. All observations contributed to the primary estimate, including 39 D and 40 E wall-delay flags. The scheduler CPU checks found zero migrations.

Job 134496046 omitted both planned sweeps during setup. The host demangler left four C++20 lambda timer names mangled, so the verifier recognized only the empty calibration. The single setup correction verified the four distinct hot timers, their call sites and scalar or AVX kernels by ELF symbol and address. It used the identical source archive, inputs and scientific references, and retained the linked native runtime. The native controls passed the signed-zero, subnormal and floating-point-mode checks.

These timings cover assembly in the first sweep. The earlier separate whole-process comparison has zero matched pairs. Later branch sweeps and whole-process elapsed remain separate measurements.

[Machine-readable evidence](lg-dtlx-avx-paired-live-assembly-20261206.json.gz) · [Earlier whole-sweep dispositions](lg-dtlx-avx-edge-projection-branch-sweeps-20261206.md)
