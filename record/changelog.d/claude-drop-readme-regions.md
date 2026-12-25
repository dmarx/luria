### Breaking

- `luria index` fills no README regions: the `luria:badges` count, the
  `luria:citation` BibTeX entry and (already) `luria:site`. The modules
  behind them (`luria.badges`, `luria.citation`, `luria.readme`) are
  removed. A README that still holds a marked region keeps its text, and
  each `luria index` names the region; delete its two markers, or make the
  README a document mantle writes ([ADR-179](record/decisions.d/ADR-179.md)).
- `luria index --check` no longer reads the README.
