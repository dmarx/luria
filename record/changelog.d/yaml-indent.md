### Fixed

- A command that edits `luria.yaml` or `views.yaml` keeps the file's own
  indentation. `luria upgrade` and `luria migrate` used to rewrite every line of
  a file indented any other way than luria's, burying the change in the diff. A
  file that mixes styles comes out in the one it uses most ([#523](https://github.com/dmarx/luria/issues/523)).
