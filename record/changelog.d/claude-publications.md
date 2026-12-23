### Breaking

- `luria concretize` no longer runs `luria index` when it finishes. A job that relied on it to refresh the views must run `luria index` after concretizing; luria's generate action already does when `views: "true"` ([ADR-tmpihlhi](record/decisions.d/ADR-tmpihlhi.md)).

### Added

- Publications ([how-to](docs/how-to/publications.md), [ADR-tmpihlhi](record/decisions.d/ADR-tmpihlhi.md)). Files listed under `publications:` say what is rendered from the record. Each one:
  - names the built-in renderers it runs: `indexes`, `books`, `chains`, `patterns`, `reports`, `record` and `readme`;
  - declares its own `views:` and keeps its own pin lock;
  - is either committed, writing into the tree, or a build publication with `out: DIR`, writing under that directory only.
- `luria index --publication NAME` renders one publication. With no option, it renders every committed one. The generate action takes a matching `publication` input.
- The lint treats only the outputs of committed publications as generated.
- A config without `publications:` behaves as before.
- `luria upgrade publications` moves `views:` into `record/publications.d/default.yaml`, and keeps the change only if the record still renders the same paths.
