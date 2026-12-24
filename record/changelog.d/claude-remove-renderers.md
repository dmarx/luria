### Breaking

- luria writes no page that mantle's publication can write ([ADR-171](record/decisions.d/ADR-171.md)): a
  scheme's index and its value pages, journal books, chain pages, pattern
  outlines and declared views. `luria.yaml` keys that asked for one are
  refused by name, each with the `views.yaml` binding that replaces it:
  - a scheme's `output` or `render: index`;
  - `views:`;
  - a journal's or chain's `output`;
  - a pattern's `output`.

  `luria upgrade publication` writes the bindings and deletes the keys
  ([how-to](../../docs/how-to/publishing.md#upgrade-a-2x-record)). Run mantle's
  `publish` action after `luria index` to write the pages.
- `luria views` is removed, and so are the status classes
  `retired-transclusions` and `view-drift`. A `lint.fail_on` naming either
  is a lint violation, as any unknown class is.
- `luria index --verify` checks only the views luria still writes: a
  hand-written file in the reports directory and a fragment link that
  reaches nothing. mantle's pages are mantle's to check.
- A record's site pages no longer list the views a document is "Rendered
  into".

### Added

- The lint reports a markdown file stamped as written by `luria index` that
  luria no longer writes and no binding names, so an upgrade leaves no
  orphan nobody regenerates.
- `luria init` writes `views.yaml`, binding the index of each scheme it
  scaffolds and the books of each journal, and its docs workflow runs
  mantle's `publish` action after `luria index`. `luria promote` binds the
  index of the scheme it creates.

### Changed

- `luria.views` is now a thin shim over the config, kept only so that the
  mantle luria pins can still read what luria writes.
