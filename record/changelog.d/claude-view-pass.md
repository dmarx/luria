### Changed

- Rendering the views does its shared work once per pass instead of once per page ([ADR-tmpar2ql](record/decisions.d/ADR-tmpar2ql.md)). Each scheme is loaded once, each template compiled once, and the record fingerprinted once; link bases are remembered per path; and a document's body is read only when a template asks for it. On nucleation the 94 view pages render in 22 s instead of 82 s, with byte-identical output. A whole `luria lint` takes 234 s instead of 306 s cold, and 136 s instead of 200 s warm.
