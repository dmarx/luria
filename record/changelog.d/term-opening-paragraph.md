### Changed

- A sourced vocabulary's term whose document has no `summary` is described by
  the first paragraph of the document's body, where it had no description
  ([ADR-156](record/decisions.d/ADR-156.md) v3).
- `promote_vocabulary` notes where a term came from in a comment when the value
  had no blurb, so the note isn't read as the term's description.
