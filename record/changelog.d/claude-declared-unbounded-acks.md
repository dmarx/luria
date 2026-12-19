### Added

- A reported pattern can declare `acknowledgement: dated`. Only a `pattern-ok` with `until <date>` then answers for its matches. An undated one is reported stale, saying to give it a date, and `luria repair --prune_stale` leaves it alone. [ADR-167](record/decisions.d/ADR-167.md).
- `luria upgrade retired-premises` declares the reliance check luria used to build in. It writes a `retired` status group on each scheme a `reliance` field holds, and a `retired-premises` pattern declared `acknowledgement: dated` from the schemes holding those fields. It adds the pattern's name to each `pattern-ok` naming a premise its document depends on, and carries `unbounded-acknowledgements` entries in `lint.fail_on`, `mute` and `baseline` to the pattern. A `fail_on` becomes a baseline at the pattern's count when it has rows. On nucleation it reports 36 dependences that no dated acknowledgement answers for.

### Changed

- An alternation's fields are read per variant. A variant follows the fields its own scheme declares, and is refused only when it holds none of them. A hop that never lands is refused only when no variant from the same scheme lands on any of the far node's labels. One pattern can now span holders that declare different fields.

### Removed

- The built-in `unbounded-acknowledgements` class. It read "retired" from built-in status words and saw only undated acknowledgements, not the dependences themselves. A record with `reliance:` runs `luria upgrade retired-premises`; a dial still naming the class is a lint error.
