### Fixed

- `luria upgrade publication` deletes the status reports luria 2.x wrote (`reference-status.md`, `pending-decisions.md`, `unbound-lineage.md`), at `paths.reports` or, with no key, at the default `docs/reports/`. A report `views.yaml` binds is kept for mantle to overwrite. Before, a record that never set `paths.reports` kept its 2.x reports, and the lint scanned them as hand-written prose.
- `luria lint` reports a 2.x status report left on disk. The reports carried an italic stamp line, not the comment every other page luria wrote carried, so the check for pages luria no longer writes missed them.
