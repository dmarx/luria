### Breaking

- `luria upgrade yaml`, `statuses`, `explicit-relations` and `value-views`
  are deleted; their sunset was 1.0.0. A record still on `luria.toml`, or
  predating declared statuses, explicit relations or value-page views,
  runs the upgrade with luria 2.2.0 first, then moves to 3.0. `luria
  upgrade NAME` for a deleted one says which release has it.

### Fixed

- A config luria refuses is printed as its message, `luria: luria.yaml: …`,
  with exit status 2 and no Python traceback. Malformed YAML is reported
  the same way. A refusal is still a `ValueError` to code that catches one.
- The old status keys are refused in one message that names every
  occurrence, grouped by key, so a record fixes them all from one run. The
  how-to it points at is a URL, since `docs/how-to/…` is luria's path and
  not the record's.
- The spent-upgrade lint no longer reports `relation-registry`, which is
  optional and no version boundary. It had been reading the deleted
  statuses upgrade's plan for it.

### Documentation

- The examples' READMEs name `luria.yaml`, which each example has, in
  place of `luria.toml`.
