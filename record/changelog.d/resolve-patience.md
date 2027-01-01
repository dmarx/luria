### Fixed

- `luria-sources resolve` no longer gives up on a host at its first refusal.
  arXiv refuses most requests at random when it is busy, so most runs settled
  nothing. It now stops after 20 refusals in a row, pausing between them; a
  refusal that says when to come back still stops it at once, and `luria lint`
  still asks once ([ADR-tmp65mwg](record/decisions.d/ADR-tmp65mwg.md), [#300](https://github.com/dmarx/luria/issues/300)).
