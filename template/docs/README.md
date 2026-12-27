# Docs

{views}

Each of these is **generated**: luria's by `luria index`, the rest by
`mantle publish` from `views.yaml`. The list above is
[written by `luria init` from this project's own
`luria.yaml`](https://github.com/dmarx/luria/blob/main/record/decisions.d/ADR-048.md),
so it names the views this record actually renders; edit it freely
afterwards, it is yours. This directory is for
*reading*; filing happens in `record/`, whose `.d`-suffixed containers hold
the sources ([LU-ADR-021](https://github.com/dmarx/luria/blob/main/record/decisions.d/ADR-021.md)).
Never edit an assembled page — the lint refuses hand edits, and anything in a
view directory the generator didn't write is an error.

This page is the one luria scaffolds by hand, and luria does not read
`docs/` ([LU-ADR-180](https://github.com/dmarx/luria/blob/main/record/decisions.d/ADR-180.md)), so nothing checks it: keep it in step with
`views.yaml` yourself, or move it into the record as a passage mantle
composes.
