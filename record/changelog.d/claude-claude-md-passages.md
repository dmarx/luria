### Changed

- This repository's CLAUDE.md is composed from passages. Its prose moved
  out of `record/views.d/CLAUDE.md.j2` into a new `SEC` scheme
  (`record/passages.d/`): `SEC-001` is the root, and its `parts:` give the
  sections in order. A passage that names a `query` (`generated-files`,
  `principles-in-force`) is followed by that derived list. The template
  now only lays the passages out. The generated-files list became a section
  of its own, and it names the Passages index too.
- A `views.yaml` at the root is this record's publication for mantle
  (mantle's publication decision): its `files.bootloader` composes CLAUDE.md from `SEC-001`,
  and mantle's `scripts/publish.mjs --parity` writes it identically below the
  stamp (dmarx/mantle#63). luria still writes the file.
