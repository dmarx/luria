### Fixed

- `luria ack` no longer disarms a directive already above the line it
  acknowledges. Acknowledging a second code on a line used to put the first
  directive out of reach, so its finding came back. The two now share a line,
  and in code, where a comment runs to the end of its line, the second code
  joins the first directive.
