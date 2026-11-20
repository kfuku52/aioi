# Native UNREST versus native three-cycle time

Use every one of the sealed 540 + 120 families, 1,000 nucleotides each, in the
previous UNREST qualification. Both native commands receive the same fixed NJ
tree/edge lengths, GTR frequencies/exchangeabilities, D/T/L propensities of
0.1/0.1/0.2 and eta 0.2. Fit the shared GTR once outside the timed comparison
using the pinned IQ-TREE setup and keep the parameter vectors for replay.
Check the native scores against the archived per-edge likelihoods. Only
the root-model option differs. Each run is a new aioi CLI process computing the
joint root report, including input/output, with one CPU thread and 180 seconds.
Tree search and shared GTR preparation are outside that estimand.

Before editing the native kernels, measure both arms on 660 families with the
previous release binary (SHA-256 fbfd041485d73dfd3de3925e6ef989a48d2dd475958dedcf0f8afadf7549c973).
Profile the root-scoring code to locate redundant work. After optimization,
compare both models under both binaries in three interleaved repetitions
on the same host. Use fixed shuffled family order, counterbalanced arm order,
four concurrent families at most, and a warmup per arm. Summarize within-family
median wall time, CPU and peak RSS. Estimate the median paired wall ratio and a
95% family bootstrap interval. Keep all failures, timeouts and missing cases.

Accept only with unchanged best root splits, equal root inventories, and max
rootwise likelihood difference below 1e-7 for both arms. Record exact score and
fit identity as well. Require a reproducible wall improvement in the targeted
arm. Verify independent pruning, sanitizers and the five-method regression on
the delivered binary. Do not promote either root model on timing evidence.
