### Added

- `luria repair --prune_stale` removes `pattern-ok:` directives that answer for nothing: a directive that answers for no match is deleted, and a code no match holds is dropped from one that still answers. A directive naming no declared pattern is left, since the name may be a typo. The re-scan that guards the repair now also compares every reported pattern's matches. [ADR-167](record/decisions.d/ADR-167.md).

### Changed

- This record's own `retired-citations` check reports a citation of a `Superseded` or `Rejected` document only, and not from a file that also cites its successor. It no longer reports citations of `Proposed` or `Deferred` documents, which the pending-decisions report covers. The `pattern-ok` directives this left answering for nothing were pruned or rewritten.

### Fixed

- A code in a directive's reason is no longer read as a citation. The reference scan hides a directive through the end of its comment, as it already hid the name and arguments. A reason such as `— superseded by ADR-035` could satisfy a pattern's successor exception and make the acknowledgement look idle, or be reported as a citation the directive could not excuse. On nucleation this removes 67 such findings. A directive shown in prose, outside a comment, still hides only its head.

- `luria repair --prune_stale` said "removed [ADR-001](record/decisions.d/ADR-001.md) a directive" for a directive it deleted; it now says "removed a directive naming [ADR-001](record/decisions.d/ADR-001.md)".
