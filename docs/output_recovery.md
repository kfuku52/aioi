# Recovering an interrupted output publication

For a prefix such as `results/family`, both analysis and history restoration use
`results/family.completed.json.writer-lock/` while publishing. A timing sidecar
uses its own `<timing-path>.writer-lock/`. The live progress log can describe
an interrupted run.

The analysis publication record is `.run.json` or `.run.json.gz` with
`--gzip`. For `reconcile` it is always the plain `.completed.json`.
The marker lists actual filenames and SHA-256 digests of the stored bytes.
Verify compressed files before decompressing them. Locks and receipts stay
plain, and the receipt records the final names including any `.gz` suffix.

If a prefix already has data files in the other compression mode, even
`--force` refuses the conflict. Use a new prefix or move the old generation
as a unit. Analysis also reserves the history filenames in both modes.

aioi withdraws the old record before replacing any member
and publishes the new record last. A normal write error restores the original
files. A rollback or cleanup error reports the recovery directory, and
`--force` respects an existing lock.

## Inspecting a lock after a process stops

First confirm that the writer has stopped on the host that started it. A PID in
the receipt can help identify it. Keep a copy of the prefix outputs and lock
directory before manual recovery. If an older aioi build wrote the lock, its history
backups can be in a sibling `.aioi-history-*` directory. Preserve that
directory and establish which writer created it before interpreting an empty
lock. The following states apply to this writer on a filesystem supporting
atomic same-directory rename.

| Files in the lock | Meaning and recovery |
|---|---|
| Neither `pending.json` nor `committed.json` | Preparation stopped before publication, or cleanup stopped after the generation was settled. The prefix files are already in their settled state. Remove the abandoned lock after inspection. |
| `pending.json` and `files/N.new` exists, where N is the last zero-based index in the receipt | The replacement record was never published. Restore the previous generation using the instructions below. |
| `pending.json` and `files/N.new` is absent | The replacement record was published just before the interruption. Keep the new generation and finish cleanup. |
| `committed.json` | The replacement record was published. Keep the new generation and finish cleanup. |

The receipt lists destination filenames relative to the lock's parent in
publication order. To restore the previous generation, process the entries
in order, leaving the record until last. For an entry with `had_original=true`,
move `files/I.old` back to the destination if that backup exists. If the backup
is absent, the original should still be at the destination or have already
been restored. For an entry with `had_original=false`, remove any newly
installed destination. Verify the restored set and then remove the abandoned
lock. If an expected original and its backup are both missing, preserve the
remaining evidence for inspection.

To finish a committed publication, check that each destination marked
`write=true` exists and that withdrawn members are absent. For history output,
verify the hashes in `.completed.json`. Remove the stale lock after these checks.
The protocol covers process termination. Power-loss durability depends on the
filesystem and storage device, and the implementation does not issue fsync.
