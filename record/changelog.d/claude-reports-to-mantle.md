### Breaking

- luria writes no status reports, and `luria reports` is gone ([ADR-171](record/decisions.d/ADR-171.md)).
  Pending decisions is now a mantle composition the record lays out: a
  passage, a `views.yaml` binding named `pending-decisions`, and SQL over
  mantle's `groups` and `citations` tables. `docs/how-to/publishing.md`
  gives the recipe. The reference-status and unbound-lineage reports are
  dropped, because `luria lint` already prints their rows, each with its
  sites. `paths.reports` is refused by name, and `luria upgrade publication`
  deletes it. The lint action's `reports-artifact` and `reports-path`
  inputs are removed.

### Changed

- The README badge links the page `views.yaml` binds as
  `pending-decisions`, and shows the count alone when nothing is bound.
