### Added

- `also_citable:` on a scheme ([ADR-tmp0o0iu](record/decisions.d/ADR-tmp0o0iu.md)) lists statuses besides `active`
  that a citation may lean on: settled, but not replaced, such as an
  answered question, a finished lead or a skimmed reading. A citation of
  such a document is no longer reported as a citation of a retired one, and
  needs no `inactive-ok`. `luria ack` refuses to write one, and an existing
  one is reported stale and trimmed by `luria repair`. `active` keeps its
  meaning everywhere else. Listing the `active` word, the `retires_on` word,
  or a word the status vocabulary lacks is refused at load.
