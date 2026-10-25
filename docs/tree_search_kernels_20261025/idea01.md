# Idea 01: SPR: omit unbounded-distance BFS

Subagent `/root/idea01_spr_unbounded` independently examined this proposal.

The distance array is never read when radius=0. Guard the complete BFS; candidate order and scores are unchanged. Strong measurement candidate.

Initial assessment was static; timing and adoption decisions are in [report.md](report.md).
