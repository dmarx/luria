### Breaking

- luria writes no page. The page of a `render: document` scheme, the record
  description and, in luria's own tree, the configuration reference are
  written by mantle's publication, from `scheme-document`,
  `record-description` and `configuration-reference` bindings in
  `views.yaml` ([ADR-180](record/decisions.d/ADR-180.md)). A `render: document` scheme keeps its `render`
  and `output` keys, but the loader refuses it until a binding writes that
  `output`. `luria upgrade publication` writes the binding, and binds a
  record description luria wrote (stamped, at `<paths.docs>/record.md`)
  where it is; `luria init` binds both.
- `luria index` renders nothing: it still sweeps a view directory and names
  a README region luria no longer fills. `luria.views`, `luria.templating`
  and the `record.md.j2` template are gone, and with them the `jinja2`
  dependency.

### Changed

- CI and the init template's workflows pin mantle at a commit that writes
  the three pages.
