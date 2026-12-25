### Breaking

- `luria site` is removed, with `actions/site` and the Quartz vault they
  built. mantle's site action publishes the record instead. Its `luria`
  input is the luria to export the record with (`luria>=3` in the template).
- `site:` in `luria.yaml` is refused by name. `luria upgrade publication`
  deletes it and moves `site.title` to `views.yaml` `title`. It names what
  has no place in mantle's site: branding, `exclude`, `page_title` and
  `social_cards`.
- The lint findings that read `site:` are removed: `unlinked-site`, and the
  warning that `site.exclude` withheld pages a `cite: page` scheme's
  citations resolve to. A `fail_on`, `baseline` or `mute` naming
  `unlinked-site` must drop it.
- `luria index` fills no README `luria:site` region. A README that still
  has one is told so on each run.
