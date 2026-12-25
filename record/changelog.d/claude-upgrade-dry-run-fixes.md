### Fixed

- `luria upgrade publication` keeps a comment written under a key it
  deletes. ruamel holds such a comment on the key above it, so deleting
  `render:` used to delete the note about the key that follows.
- The lint no longer reports a page of a per-term composition binding
  (`each: briefs`, output `docs/briefs/{term}.md`) as a page nobody writes.
  It already knew a value page's `{term}`; now it knows a term's.
