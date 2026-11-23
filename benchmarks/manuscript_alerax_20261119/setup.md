# Software used on the M2 Max

The upstream AleRax v1.4.3 tag points to 4270ec8b7cfd8c21ec0a2fa04c724cc853983c8a. This build used its unmodified recursive checkout, including GeneRaxCore 09afa80c37efa7f843cc4266e8b5a065bf038ee1 and coraxlib 5acc49dfa0bc5b0a6dac06ab504b1afce777959c. Configure with CMake in Release mode, DISABLE_MPI=ON, CMAKE_POLICY_VERSION_MINIMUM=3.5. Build the alerax target. The native MrBayes executable came from the official release asset mb_3.2.9_mac_arm64. Both executable SHA-256 digests are in protocol.json.

On the original macOS machine, run fit.py with the two native executable paths, then extend.py, score.py, report.py and plot.py. The final script takes the AleRax data directory, original six-arm data directory and desired figure directory as positional arguments. Inputs, tree sampling settings, time limits, MCMC diagnostic criteria, seed generation, exact scoring, duplicates and failed fits are specified in design.md and extension.md. Existing output requires exact keys and receipts. Input alignment strings, trees, gene mappings and RNG seed enter inference. Known event labels and generating trees enter score.py after inference.

Sources: https://github.com/BenoitMorel/AleRax/releases/tag/v1.4.3 and https://github.com/NBISweden/MrBayes/releases/tag/v3.2.9.
