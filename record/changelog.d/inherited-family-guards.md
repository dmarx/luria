### Breaking

- `luria collect` refuses a fragment directory that holds files and that `luria.yaml` never declared. With no `fragments:` block it used to collect the shipped default, `record/changelog.d`, and delete the files in it. To keep collecting it, add the lines the refusal names ([#136](https://github.com/dmarx/luria/issues/136), [ADR-tmpky7q2](record/decisions.d/ADR-tmpky7q2.md)).

### Changed

- The record description marks a scheme, journal or fragment directory that is luria's shipped default rather than something `luria.yaml` declares ([#136](https://github.com/dmarx/luria/issues/136)).
