### Added

- `luria repair --prune_stale` removes `pattern-ok:` directives that answer for nothing: a directive that answers for no match is deleted, and a code no match holds is dropped from one that still answers. A directive naming no declared pattern is left, as is one whose reason cites a code, since deleting the comment would delete a citation a pattern's exception may read. The re-scan that guards the repair now also compares every reported pattern's matches. [ADR-167](record/decisions.d/ADR-167.md).

### Changed

- This record's own `retired-citations` check reports a citation of a `Superseded` or `Rejected` document only, and not from a file that also cites its successor. It no longer reports citations of `Proposed` or `Deferred` documents, which the pending-decisions report covers. The `pattern-ok` directives this left answering for nothing were pruned or rewritten.

### Fixed

- `luria repair --prune_stale` said "removed [ADR-001](record/decisions.d/ADR-001.md) a directive" for a directive it deleted; it now says "removed a directive naming [ADR-001](record/decisions.d/ADR-001.md)".
