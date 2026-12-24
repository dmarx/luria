### Fixed

- The docs-index check now treats the directory of a file mantle publishes
  once per term (views.yaml `files:` with `each:` and `{term}` in its
  output) the way it treated a luria per-term view's directory. It no
  longer asks the docs index to link every page there.
