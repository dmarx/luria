### Added

- A plain field can declare `type: integer`, with an optional `default`,
  `min` and `max` ([ADR-tmpt1bm2](record/decisions.d/ADR-tmpt1bm2.md)). The lint checks that the value is a whole
  number within the bounds, and refuses a boolean, a fraction or a list.
  An absent field is read as its default by the checks, the record page and
  the views, as a vocabulary's default is, so a template can sort on the
  field without guessing what an unwritten value means. A malformed
  declaration is refused when the config loads: a `default`, `min` or `max`
  without a type, a bound that is not a whole number, `min` above `max`, a
  default outside the range, `required` with a default, and `many`.
