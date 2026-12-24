### Breaking

- The `lint` action writes and uploads the status reports only when
  `reports-artifact` names an artifact, and names none by default: a
  disclosure is opted into ([DP-010](record/principles.d/DP-010.md)). On nucleation the reports were a
  minute of every lint, for an artifact nobody read. A workflow that wants
  them passes `reports-artifact: doc-reports`, the old default.

### Added

- `luria reports` says once per run that it is deprecated: a status report
  is to be a query view mantle lays out from `luria export` ([ADR-171](record/decisions.d/ADR-171.md)). It
  still writes the reports.

### Changed

- `luria repair` and `luria lint` read less, with the same output. On
  nucleation, warm, repair fell from 67s to 41s and lint from 164s to 90s
  (see the devlog entry for the measurements). Within one run, the corpus
  listings, its stat fingerprint, the parse of each document and each fact
  family are read once and shared until something is written. Repair asks
  git for a document's former alias only when the document changed since
  the commit, and skips a file with no temporary spelling when it upgrades
  legacy spellings.
