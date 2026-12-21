### Fixed

- A vocabulary sourced from a scheme (`source: TOPIC`) that declares no
  `label` or `blurb` takes the scheme's `title` and `blurb`, so the
  field's description and a value page's account of its set are no
  longer empty ([ADR-156](record/decisions.d/ADR-156.md)). `source:` alone is a whole entry; a record
  declaring both can drop the vocabulary's.

### Changed

- `promote_vocabulary` with `keep_values: true` moves the vocabulary's
  `label` and `blurb` to the new scheme and keeps only `alert` beside
  `source`, rather than describing the set twice.
