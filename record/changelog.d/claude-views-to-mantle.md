### Changed

- A file that mantle's publication binds (`views.yaml` `files:`) is left to
  mantle. `luria index` doesn't write it, `--check` doesn't report it stale,
  and it isn't swept from a view directory. A value page mantle writes is
  linked as a luria view's was. luria reads only where each binding's file
  lands, and a record without a `views.yaml` is unchanged.
- This record's decision index and its pages per tag and per status are
  written by mantle, and its `views:` are gone.
