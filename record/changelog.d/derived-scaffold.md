### Fixed

- `luria new` leaves out a derived field the template carries. Its value comes
  from another field, so every document filed from such a template started in
  violation ([#235](https://github.com/dmarx/luria/issues/235)).
- `luria init` no longer writes a workflow that cites one of luria's own
  decisions as if it were the new record's, which `luria ack` then listed
  as an unresolved code.
