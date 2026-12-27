### Breaking

- `paths.docs` is retired ([ADR-180](record/decisions.d/ADR-180.md), item 4). luria writes no page, so
  the directory it wrote two of them into names nothing: each page is
  where its views.yaml binding puts it. The loader refuses the key and
  says so; `luria upgrade publication` binds a record description luria
  left there, then deletes the key. Needs mantle with the `docs-index`
  layout (`dmarx/mantle#101`): an older mantle's record meta reads the
  attributes this removes.

### Changed

- `luria init` no longer scaffolds `docs/README.md` by hand. It binds
  mantle's `docs-index` layout there in `views.yaml`, which lists every
  page the other bindings write, so the list cannot drift from them. A
  `docs/README.md` the project already wrote stays its own and is left
  unbound.
