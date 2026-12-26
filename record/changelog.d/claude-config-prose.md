### Changed

- The configuration reference's prose is filed in luria's record, as
  passages that name the section they describe in a `configuration:` field
  ([ADR-180](record/decisions.d/ADR-180.md)). Its codes are now linked and checked like any other record
  prose. `luria export` carries the reference's facts in luria's own tree
  (`descriptions`, row `configuration`): the schema's sections and rows with
  that prose joined to them, so the page can be laid out by mantle.

### Fixed

- The reference describes `lint.divergent_relations`, which had a section
  headed only by its class name.
