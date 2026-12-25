### Added

- A page stamped by `mantle publish` that no views.yaml binding writes any
  more is a violation, as a page stamped by `luria index` that luria no
  longer writes already is. For example, a document whose `path:` moved
  leaves its old page behind.
- A views.yaml `documents` binding counts as mantle's publication: luria
  reads each of its scheme's documents' `path:` (or the binding's `field`),
  treats those files as generated, and does not scan them.

### Documentation

- luria's documentation pages are documents of its own record:
  `record/docs.d/DOC-NNN.md`, written by mantle to the files under `docs/`
  that readers already use. Edit the DOC, not the page.
