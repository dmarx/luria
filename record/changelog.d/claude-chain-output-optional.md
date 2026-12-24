### Changed

- A chain's `output:` is optional. A chain without one is still walked and
  checked, but luria writes no page for it, and mantle's publication can
  write the page instead (views.yaml `files:` with `layout: chain`).
- A file that mantle's publication writes is treated as generated, like the
  view luria wrote in its place: the lint doesn't scan it, and
  `luria link --fix` doesn't rewrite it.
