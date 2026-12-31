### Added

- `luria mcp` serves luria's write operations to an agent over the Model
  Context Protocol (stdio), beside mantle's read-only record server. Its
  first two tools: `source_of(path, line)` names the views.yaml binding
  that writes a generated file and the passage, and the line of it, that a
  given line comes from (or says why it cannot); `edit_source(path, old,
  new)` replaces text once in a record document or luria.yaml, refused in
  luria's own words when luria would refuse the result. It never commits
  or pushes ([ADR-tmp85fjk](record/decisions.d/ADR-tmp85fjk.md)).

### Changed

- `lint.check_document` holds a document's own frontmatter checks, which
  `check_frontmatter` ran inline, so that an edit is checked by the same
  code before it is written.
