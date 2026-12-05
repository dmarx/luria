### Added

- An opt-in lint class, `divergent-relations` ([#423](https://github.com/dmarx/luria/issues/423)). It reports a
  reference field declared on several schemes that names a different
  converse, direction, explanation or invariant on some of them. Different
  targets and cardinality are not reported: a relation can point at
  different schemes and stay the same relation.
  - `lint.divergent_relations: true` turns it on.
  - A mapping of field name to reason turns it on and acknowledges those
    fields. An acknowledgement whose field no longer differs is reported.
  - Off by default. Each check is per-scheme, so luria had no way to see
    that copies of one relation had drifted apart.
