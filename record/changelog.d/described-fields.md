### Changed

- A field may be declared with only a `blurb` or `label`. The record
  description lists it as optional and says what it is for, and nothing checks
  it. It used to be refused unless it also carried a constraint ([#319](https://github.com/dmarx/luria/issues/319)).
- The template check no longer reports a list in an untyped field, which may
  hold any value.
