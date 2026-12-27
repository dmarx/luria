### Breaking

- Which text checks read which files is the record's to say, not
  luria's ([ADR-tmpuydai](record/decisions.d/ADR-tmpuydai.md)): a top-level `checks:` table names bundles of
  checks, and a role's `checks:` binds bundles to its files. luria
  builds no file set in, so `code.globs` is refused when the config
  loads, and a record that binds no check is a lint violation. Run
  `luria upgrade check-bundles`: it writes the four file sets luria read
  until now as roles (`sources`, `code`, `workflows`, and `cited` on any
  role that named paths) and the bundles that reproduce what each got,
  then deletes `code.globs`, keeping its comments.

### Added

- `roles.X.sources: true` names the record's own sources, read from its
  schemes, journals and fragments. A role never includes a generated
  file.
- `luria lint --explain PATH` prints the roles that name a file, their
  bundles, and the checks they resolve to.
- `luria lint --checks NAME` (a bundle or a check) and `--role NAME`
  narrow what the text checks report, so CI can split them across jobs.
  The reference scan still reads the whole corpus, and the record checks
  run in every job.

### Changed

- `luria concretize` renumbers temporary codes in every file a role
  names. A workflow file the old `code.globs` missed, such as a
  `.yaml` one, is renumbered and scanned for citations now.
