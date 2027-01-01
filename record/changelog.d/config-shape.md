### Fixed

- A `luria.yaml` of the wrong shape is refused by name instead of crashing: a
  scheme with no `dir:`, a journal with no `output:`, an entry with nothing
  under it, or a table written as a list ([#330](https://github.com/dmarx/luria/issues/330)).
- A family or settings table with nothing under it, as when every entry is
  commented out, reads as an empty one instead of crashing. `remotes:` alone
  declares no remotes.
