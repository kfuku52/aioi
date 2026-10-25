# Idea 02: SPR: reuse a vector FIFO

Subagent `/root/idea02_spr_radius` independently examined this proposal.

Visit children then parent directly, preserving distances and eliminating adjacency copies/deque allocation. Combine with local touched-distance reset. Measure bounded radii and retained memory.

Initial assessment was static; timing and adoption decisions are in [report.md](report.md).
