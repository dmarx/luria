### Added

- **A relation registry** ([ADR-tmp4mhl8](record/decisions.d/ADR-tmp4mhl8.md), [#423](https://github.com/dmarx/luria/issues/423)). A top-level `relations:`
  table declares a relation once: its `field`, `converse`, which side is
  `derived`, and `between`, each source scheme mapped to its targets.
  Luria writes the forward declaration on every source and the converse
  on every target. A scheme can still declare a registered field to
  narrow it (`required`, `required_when`, `forbidden_when`, `label`,
  `blurb`). Declaring it as anything else is refused at load.
- **Shared fields.** A top-level `fields:` table declares a field table
  once, and a scheme takes it with `use: [name]`. The scheme's own table
  for that field, if any, is laid over the shared one.
- **`luria upgrade relation-registry`** rewrites a per-scheme config to
  use both tables:
  - it keeps comments, and prints any it could not keep;
  - it reports each field it left per scheme, and why;
  - it writes only if the result loads to the same declarations as
    before.

  On Nucleation's config it cut 3,209 lines to 2,268.

A config without these tables loads as before.
