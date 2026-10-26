# Base image: sha256:875a6b5926b47eabed44cd8de5f6820b416a378da2945e26edaf379317be438a
FROM local/aioi-safety-base:20261026
USER root
RUN apt-get update && apt-get install -y --no-install-recommends clang libclang-rt-dev && rm -rf /var/lib/apt/lists/*
