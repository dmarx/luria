### Fixed

- The docs index check no longer asks for an entry per page of a view
  rendered per term ([ADR-150](record/decisions.d/ADR-150.md)). The pages' directory is the generator's, as a
  tag directory is, so `luria lint` exempts it as it exempts other generated
  view directories. Before, a project adopting `each:` passed its branch
  lint, where views are not generated, and failed on its default branch,
  with one "missing index entry" per page.
