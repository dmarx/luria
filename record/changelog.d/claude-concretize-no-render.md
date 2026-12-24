### Breaking

- `luria concretize` no longer runs `luria index` when it finishes, so it rewrites sources only. A job that relied on it to refresh the generated views must run `luria index` afterwards. luria's generate action already does this when `views: "true"`. The hidden render was why a record whose CI had stopped rendering views still had them rewritten every time a code was numbered.
