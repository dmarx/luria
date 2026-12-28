### Fixed

- `luria repair` drops an entry from a relation list that has comments
  between its entries. It read the list only up to the first comment, so
  dropping the entries above one removed the field's header and orphaned
  those below: `repair` crashed on the frontmatter it had just broken, or,
  where the field above was also a list, would have merged them into it. An
  entry below a comment, or with a trailing one, was not dropped at all.
  Found moving the anthology of the SOTA onto luria 3.2.0, where 16
  documents explain an entry this way.
