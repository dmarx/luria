### Fixed

- `luria upgrade relation-registry` puts every comment above the key it
  explained. ruamel files a comment under the key before it, so the upgrade
  deleted the comment above a key that follows a moved declaration (a
  scheme's `corrects`, say), and left a moved declaration's comment over
  whatever came after it. Now a comment on a moved field or relation goes
  above its entry under `fields:` or `relations:`, once even if schemes
  repeated it. A comment on a key that stayed stays above that key. A
  trailing `# comment` moves with its key. The upgrade reports a comment as
  lost only when its words appear nowhere in the result, and that report now
  counts trailing comments too.
