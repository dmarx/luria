### Added

- A view may render once per term of a vocabulary ([ADR-150](record/decisions.d/ADR-150.md)). With
  `each: VOCABULARY` and `{term}` in the output's file name, one template
  renders one page per term, and reads the term as `term` (`value`, `label`,
  `blurb`). Each page is a view named `NAME/VALUE`, pinned and reported by
  that name. A page whose term is gone is an orphan, which `luria index`
  removes.
