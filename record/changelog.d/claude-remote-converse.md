### Fixed

- A reference that may name a remote's codes and declares a converse no
  longer crashes `luria repair` and the citation scan with `KeyError`. The
  remote has no far side to hold the converse, so `relations.pairs()` now
  yields pairs only for local targets. `superseded_by: {scheme: [LIT,
  ANTH], converse: supersedes}` was valid config that failed at the first
  document scan.
