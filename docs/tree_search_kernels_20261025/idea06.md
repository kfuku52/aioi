# Idea 06: SPR: bounded rollback IDs

Subagent `/root/idea06_spr_undo` independently examined this proposal.

SPR preserves labels and child counts. Store up to six unique edited NodeIds, restore parent/length/children from immutable source without Node allocations. Exhaustive public compatibility and sanitizer required.

Initial assessment was static; timing and adoption decisions are in [report.md](report.md).
