### Added

- A record can name its own clingo programs under `logic:`: a `.lp` file
  in the repository, the fact families it reads, and the atoms it reports.
  Each reported atom is a warning class `<program>.<predicate>`, gated by
  `fail_on`, `baseline` and `mute`, and acknowledged by `pattern-ok:` in the
  document its first argument names. A program with `#script` or
  `#include` is refused at load. One that has other than one answer set is a
  lint violation naming it ([ADR-185](record/decisions.d/ADR-185.md)).
- `facts.INTERFACE` declares each fact family's predicates and arities, the
  interface a record's program reads. Changing it is a breaking change.
