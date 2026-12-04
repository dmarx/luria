### Added

- A template can ask what lands on a document and what rests on it
  ([ADR-tmp6amhn](record/decisions.d/ADR-tmp6amhn.md)): `inbound(doc, *fields)` and `outbound(doc, *fields)` give
  every relation into or out of a document, and `dependents(doc)` gives the
  reliance closure's count.

### Fixed

- A template reads a relation from either side, as chains, patterns and the
  lint do (`held/4`). A reference attribute such as `d.rests_on` now
  includes what another document states in the converse, after what the
  file itself states.

### Changed

- A view asks for the relations, the reliance closure, each document and
  each source line once per render. A 2,800-line page in nucleation went
  from 51 s to 3.9 s.
