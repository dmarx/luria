### Added

- A pattern node's `WHERE` joins comparisons of its own fields with `AND`
  and `OR`, with `AND` binding tighter and parentheses to group:
  `(r:LIT WHERE r.status IN retired AND NOT r.status IN citable)`
  ([ADR-tmp2usqn](record/decisions.d/ADR-tmp2usqn.md)). A node, or one `OR` alternative of it, that can match no
  document is refused at load. `XOR` and `NOT (...)` over a condition are
  refused with the rewrite that says the same.
- [DP-tmplubjg](record/principles.d/DP-tmplubjg.md), "Complete the construct a case opens".
