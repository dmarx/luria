### Changed

- `luria init` scaffolds a `code` role that names `views.yaml`, and
  `luria upgrade check-bundles` writes one where the file exists. Its blurbs
  and comments cite the record, but no role read it, so a wrong code there went
  unreported and `luria concretize` left temporary codes in it. A record
  already on roles adds `views.yaml` to the `paths:` of a role with
  `checks: code` ([#510](https://github.com/dmarx/luria/issues/510)).
