### Fixed

- `luria repair --prune_stale` drops a directive's first code together with
  the comma after it. It used to take the space before the code instead,
  leaving `pattern-ok: retired-citations, ADR-027` for `retired-citations
  ADR-020, ADR-027` less [ADR-020](record/decisions.d/ADR-020.md): the directive still worked, but it read as
  if the comma belonged to the name. Narrowing the anthology of the SOTA's
  check left 16 such directives.
