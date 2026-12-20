### Added

- `luria upgrade declared-meanings` writes the status meanings luria still
  supplies as configuration the record owns: an `undecided` group per
  scheme with `pending: undecided`, a `required_when` on each successor
  field that states no status rule, and a named group for each view's
  `in_force=` call. Findings, reports and views read the same before and
  after ([ADR-167](record/decisions.d/ADR-167.md), [#448](https://github.com/dmarx/luria/issues/448)).
- The `builtin-meanings` lint class names each meaning a record still
  leans on luria for, until the old keys go.

### Changed

- `luria init` and the template declare `pending: undecided` and an
  `undecided` group, so a new record leans on no built-in meaning.
- `luria new` starts a document at the first word of its scheme's
  `pending` group when the record declares one.

### Documentation

- The declared-meanings how-to gains the step for this upgrade.
