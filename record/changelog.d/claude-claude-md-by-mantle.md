### Changed

- mantle writes this repository's CLAUDE.md, not luria. The `bootloader`
  view and `record/views.d/CLAUDE.md.j2` are gone. CI's `docs-generate` job
  runs mantle's `publish` action (pinned to a mantle commit) after `luria
  index` and commits the file as the bot. `docs-check` lays it out on a
  pull request, so a passage tree that no longer composes fails there. The
  file's stamp now names `mantle publish` and its root passage.
