### Breaking

- luria no longer reads `paths.docs` ([ADR-180](record/decisions.d/ADR-180.md)). Every page there is one
  luria or mantle writes, so the reference checks, the lint's citation
  counts, `luria link` and `repair` read the record's sources, the files at
  the root and `code.globs` instead. A hand-written page under `docs/` is no
  longer checked: file it in the record, as a DOC or a passage, or name it
  in `code.globs`. `luria upgrade docs-scan` lists the ones a record still
  has.
- The docs-index check is removed: `docs/README.md` no longer has to link
  every page under `docs/`.

### Fixed

- `repair` no longer edits a page mantle writes once per term
  (`output: …/{term}.md`). It pruned a directive that page carried from its
  source, mantle wrote it back, and each promotion made two commits.
