### Added

- Coverage rules: a top-level `coverage:` table declares that every value of
  a vocabulary (optionally only those whose source document is at a status)
  is named in a field by some document of a scheme (optionally at a status
  or status group). Each rule is a warning class named after it, gated by
  `fail_on`, `baseline` and `mute`, and acknowledged by `coverage-ok:` in the
  value's source document ([ADR-183](record/decisions.d/ADR-183.md)).
