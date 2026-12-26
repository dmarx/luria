### Added

- `luria export` writes a `descriptions` table: one row per page that
  describes the record rather than listing it, with the page's facts as
  JSON. Its `record` row holds what the record description is made of
  (each scheme's contract, the kinds `luria new` files, the settings off
  luria's defaults), so a generator laying the page out derives none of
  it again ([ADR-180](record/decisions.d/ADR-180.md), item 4).
