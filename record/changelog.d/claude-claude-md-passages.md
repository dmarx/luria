### Changed

- This repository's CLAUDE.md is composed from passages. Its prose moved
  out of `record/views.d/CLAUDE.md.j2` into a new `SEC` scheme
  (`record/passages.d/`): `SEC-001` is the root, and its `parts:` give the
  sections in order. A passage that names a `query` (`generated-files`,
  `principles-in-force`) is followed by that derived list. The template
  now only lays the passages out. The generated-files list became a section
  of its own, and it names the Passages index too.
