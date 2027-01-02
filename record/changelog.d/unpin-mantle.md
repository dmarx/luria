### Changed

- The workflows `luria init` writes run mantle's `main` and not a commit of
  it, so a record's site and published files follow mantle without an edit. To
  move a record made before this, change `dmarx/mantle@COMMIT` to
  `dmarx/mantle@main` in `pages.yml`, and `dmarx/mantle/publish@COMMIT` to
  `dmarx/mantle/publish@main` in `docs.yml` ([ADR-tmpugk2k](record/decisions.d/ADR-tmpugk2k.md)).
