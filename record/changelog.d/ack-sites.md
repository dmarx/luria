### Fixed

- `luria ack` writes a directive only where it is read as a comment. A citation
  in frontmatter gets a `#` comment above its field, where `<!-- -->` used to
  become part of the value or break the YAML ([#321](https://github.com/dmarx/luria/issues/321)). One inside a docstring or
  a fenced block is named and left alone, where `#` used to be written into
  the text and acknowledge nothing ([#320](https://github.com/dmarx/luria/issues/320)).
- `luria ack --scope file` keeps a shebang and a coding line first.
