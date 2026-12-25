### Changed

- luria's CI and the `luria init` docs workflow pin mantle's `publish`
  action at `454c4768`. That mantle exports a pattern's `facet_by` values
  without a luria page for the pattern, so an outline that views.yaml binds
  keeps each row's facets on luria 3.0 (dmarx/mantle#87).
