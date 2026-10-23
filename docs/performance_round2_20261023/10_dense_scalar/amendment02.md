# Premeasurement candidate redesign 02: residual grouping only

2026-10-23, after Release audit and before any timing. The combined local-scalar
substitution/four-row residual candidate failed the exact-output gate. Full sources,
compiler commands, binaries, transcripts and driver are preserved in
`attempt01_bit_mismatch/` under this proposal's result directory. There is no
performance measurement for that rejected candidate. Small returned-double bit
changes appear once scalar backward rows reach the compiler's loop threshold;
compiler contraction/vectorization is being inspected as the likely mechanism.

The revised candidate retains `DenseLu::substitute` byte-for-byte, including all
original loads/stores. Only `solve` groups four independent residual rows, with
per-row j ordering and subsequent row maxima/check ordering unchanged. Thus the
original scalar solutions and positive-witness math are preserved directly. The
strict gate still requires identical solution bits, residual acceptance/rejection,
exception code/message and witness bits/exceptions. No tolerance or compiler/FP
flag changes are permitted. Both Release allocator forms and independent Decimal80
checks must pass before timing.

The same sixteen registered cells, seeds, input scales, repetitions, warmups,
alternating seven pairs and >=5%/no >3% regression adoption gate remain. The failed
attempt stays visible. This redesign is an implementation correction to the same
proposal; it does not exclude any workload or test. All builds/audits remain under
the shared serial wrapper, and timing uses the native allocator executable.

Pre-timing boundary corpus registered with this redesign: each reference flag,
Hilbert dimensions 8,9,10,11, RHS `1+ldexp(integer/51,-exponent)`, integer drawn
uniformly by seeded mt19937_64 modulo101 minus50; exponents9..31 and64trials each.
Seed2026102310. Total11,776cases straddle cancellation-sensitive residual checks.
The entire accepted-result bits and exception transcripts must agree exactly;
no cells may be excluded. This audit is deliberately run before the first timing.
