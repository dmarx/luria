### Added

- `undescribed-fields`, a warning class beside `undescribed-schemes`: a plain
  field, a vocabulary, a relation or a vocabulary value that declares no
  `blurb`. Off by default; `lint.describe` names the kinds to check
  (`fields`, `relations`, `values`), and `lint.describe_ok` excuses one with
  its reason ([ADR-184](record/decisions.d/ADR-184.md)).

### Fixed

- The reference's list of warning classes named neither `derived-relations`
  nor `divergent-relations`; a test now holds it to the classes the lint has.
