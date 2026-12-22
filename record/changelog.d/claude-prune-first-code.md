### Fixed

- `luria repair --prune_stale` drops a directive's first code together with
  the comma after it. It used to take the space before the code instead, so
  `pattern-ok: gate A, B` less `A` read `pattern-ok: gate, B`. The
  directive still worked, but it read as if the comma belonged to the name.
  Narrowing the anthology of the SOTA's check left 16 such directives.
