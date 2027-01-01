### Fixed

- `luria new` files `--title`, `--summary`, `--status` and `--body` exactly as
  typed. Fire read each as a Python literal, so `--title "One, two"` crashed
  for a scheme document and titled a journal entry `('One', 'two')`; now the
  shell's quotes are all it takes. `--tags` and declared fields still take a
  comma-separated list.
- A title holding both kinds of quote, or a backslash, is written as valid
  YAML; it used to be written with Python's escaping ([#522](https://github.com/dmarx/luria/issues/522)).
