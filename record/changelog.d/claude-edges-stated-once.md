### Breaking

- An edge is stated once ([ADR-174](record/decisions.d/ADR-174.md)). `luria link --fix` no longer writes a
  relation's converse into the other document, and a symmetric or
  undirected pair held on one side only is no longer a finding. Every
  reader gets the reverse by querying: luria's own checks through the
  relations solve, `luria export` as `WHERE target = ...`, mantle's site on
  the far document's page. A record that wants raw files to show both sides
  declares `complete: true` on the relation, and completion and the
  `one-sided-relations` finding then work as before. A directed pair with a
  `derived` side cannot be complete.
- The `undirected-relations` class is gone. A `fail_on`, `mute` or
  `baseline` that names it is reported as naming no class.

### Added

- `duplicate-relations`: an edge stored on both documents of a relation
  stated once. `luria repair` drops the copy in the document whose code
  sorts later, so removing an edge takes one edit. On nucleation this finds
  753 second copies, and the edges every reader sees are unchanged after
  the repair.
- `luria export` indexes `edges.target`, so reading an edge backwards is a
  lookup.
