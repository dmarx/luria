### Breaking

- `luria index` is retired ([ADR-tmpsxskv](record/decisions.d/ADR-tmpsxskv.md)). It rendered no page since luria
  stopped writing views, and `--check` could not fail. Run with any flags,
  it exits 2 and says what replaced it: delete the step. The generate
  action drops its `luria index`, `--check` and `--verify` steps and its
  `verify` input.
- `luria lint` fails on a fragment link that reaches only an `<a name=>`
  or nothing at all, the check `luria index --verify` ran. It reads
  sources, so it now runs wherever the lint does, a contributor's machine
  included.
- `luria lint` fails on a README region luria filled until 3.0
  (`<!-- luria:badges -->` and the like), which `luria index` only printed
  a line about. Keep the region's text as prose and delete its markers.

### Removed

- `luria.ci` and `luria.view_checks`, and `adr_index`'s rendering and
  staleness functions. `adr_index` keeps the document reading the other
  commands share.
