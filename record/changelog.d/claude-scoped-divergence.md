### Changed

- A `divergent-relations` acknowledgement can name the converses it
  accepts: `{converses: [grounds, rests_on], why: ...}`, with `null` for
  "no converse" ([#423](https://github.com/dmarx/luria/issues/423)).
  - A converse outside the list is still reported.
  - So is a difference of direction, explanation or invariant among the
    declarations that share an accepted converse.
  - An accepted converse that no declaration names any more is reported.
  - The reason-only form, which excuses the whole field, still works.
    Prefer the scoped form: the reason-only form also hid drift added
    after it was written.
