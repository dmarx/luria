**Breaking.** A value page (`<view>/<field>/<value>.md`) exists only because a view renders it. Declare one per field with `each: SCHEME.field`:

```yaml
views:
  note-tags:
    template: luria:scheme-value.md.j2   # or your own template
    each: NOTE.tags
    output: docs/notes/tags/{term}.md
```

Without such a view, `luria index` neither renders nor links a page per value, and deletes the pages it wrote before. `schemes.X.templates` is refused. To keep a record's pages as they were, run `luria upgrade value-views`: it declares a view for each grouped field and folds `templates.value` into it ([ADR-tmpzjlw1](record/decisions.d/ADR-tmpzjlw1.md)).
