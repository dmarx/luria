### Changed

- The fact cache now also keeps two whole-record results between commands: every clingo solve, keyed by its program and facts, and the assembled reference scan, keyed by the content of every file it reads and the day ([ADR-162](record/decisions.d/ADR-162.md)). `luria lint` and `luria index --verify` no longer each redo them. On nucleation, after a one-file edit, the two take 126 s together instead of 148 s, with output identical to `LURIA_NO_CACHE=1`.
