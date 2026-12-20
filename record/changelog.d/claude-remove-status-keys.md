### Breaking

- `schemes.X.active`, `also_citable` and `retires_on`, and a view's
  `docs(..., in_force=...)`: a record naming one fails to load, with what
  to declare instead ([ADR-167](record/decisions.d/ADR-167.md), [#448](https://github.com/dmarx/luria/issues/448)). Run the upgrades
  with luria 2.2.0 first, then delete the keys, or declare each by hand:
  [Move a record onto declared status meanings](docs/how-to/declared-meanings.md)
  covers both.
- The built-in Proposed and Deferred: with `pending:` unset the pending
  report selects nothing, and says so. `luria upgrade declared-meanings`
  (2.2.0) declares them.
- `luria upgrade retired-citations`, `retired-premises` and
  `declared-meanings` are gone: run them with 2.2.0 before moving past it.

### Removed

- The `builtin-meanings` lint class.
- The `active`-word vocabulary check, and the record description's
  in-force column.

### Changed

- `luria upgrade explicit-relations` writes an old config's `active` and
  `retires_on` words as the successor reference's conditions and drops the
  keys.
- `luria promote`'s `active:` option is `status:`, the status the promoted
  documents get; `active:` is refused.
- The principles page states every principle's status.
- `luria new` starts a document with no template and no pending group at
  its vocabulary's first word.
