# luria/source_edit.py
"""`edit_source`: replace one passage of text in a source the record keeps.

The edit an agent makes after `source_of` has named the passage: exact
old text, exact new text, and the old text must occur exactly once — the
same bargain as an editor's string replacement, so a stale or ambiguous
`old` is refused rather than applied to the wrong place.

What makes it luria's rather than any editor's is that the result is
checked by luria's own loaders before it is written, and refused in their
words:

- **A record document** — any scheme's, a passage among them — is checked
  by the lint's own per-document checks (`lint.check_document`: its
  frontmatter's shape, the title and the heading agreeing, its status) and
  its scheme's contract (`contract.violations`: required fields,
  vocabularies, references that must resolve). A finding the document had
  before the edit is reported and does not block it; only a finding the
  edit introduces refuses it.
- **luria.yaml** is loaded from the new text (`config.load(text=...)`),
  so a configuration luria would refuse is refused with luria's message.

Anything else is refused: a file mantle generates (its source is what to
edit; `source_of` names it), and a file luria cannot validate (views.yaml
is mantle's to check; a hand-kept page is no record source). Paths outside
the repository are refused. The edit is to the working tree only: nothing
here commits, pushes or opens a pull request. Checks that read the whole
record (a citation in prose, numbering, uniqueness across documents) are
`luria lint`'s, and the answer says to run it.
"""

from __future__ import annotations

from . import writes
from .adr_index import parse_frontmatter
from .config import CONFIG_NAME, ConfigError, current, load
from .provenance import Refused, code_of, inside, source_of

__all__ = ["Refused", "edit_source"]


def _scheme_of(target):
    for scheme in current().schemes.values():
        if scheme.dir.resolve() == target.parent and target.suffix == ".md":
            return scheme
    return None


def findings(scheme, rel: str, text: str) -> list[str]:
    """What luria's per-document checks say about `text` as the document at
    `rel`: the lint's frontmatter checks, then its scheme's contract."""
    from . import contract, lint, referents, statuses
    errors: list[str] = []
    try:
        meta, body = parse_frontmatter(text)
    except Exception as why:          # YAML's own error, in its words
        return [f"{rel}: frontmatter is not valid YAML — {why}"]
    lint.check_document(errors, scheme, rel, text, meta, body)
    c = contract.for_scheme(scheme)
    if meta and not c.empty:
        known = {t: contract.resolvable(t)
                 for f in c.fields for t in contract.targets(f)}
        errors += contract.violations(c, rel, statuses.normalised(meta), known,
                                      referents.Lookup())
    return errors


def edit_source(path: str, old: str, new: str) -> dict:
    """Replace the one occurrence of `old` in the source at `path` with
    `new`, if luria accepts the result."""
    target, rel = inside(path)
    if not target.is_file():
        raise Refused(f"{rel}: no such file in the working tree")
    where = source_of(rel, 1)
    if where["generated"]:
        raise Refused(
            f"{rel} is generated (views.yaml `files.{where.get('binding')}`): "
            f"mantle rewrites it from its sources, so an edit here is undone. "
            f"Ask `source_of` with the line you want to change for the "
            f"source that holds it, and edit that")
    cfg = current()
    scheme = _scheme_of(target)
    is_config = target == (cfg.root / CONFIG_NAME).resolve()
    if scheme is None and not is_config:
        raise Refused(
            f"{rel}: luria cannot validate this file, so it does not write it: "
            f"edit_source writes a record document (a file of a scheme's "
            f"directory: {', '.join(sorted(cfg.rel(s.dir) for s in cfg.schemes.values()))}) "
            f"or {CONFIG_NAME}")
    if old == new:
        raise Refused("`old` and `new` are the same text; there is nothing to change")
    if not old:
        raise Refused("`old` is empty; give the exact text to replace")
    text = target.read_text(encoding="utf-8")
    count = text.count(old)
    if count == 0:
        raise Refused(f"{rel}: `old` does not occur in the file as it stands; "
                      f"read it again (`source_of` gives the line's exact text)")
    if count > 1:
        raise Refused(f"{rel}: `old` occurs {count} times; give enough of the "
                      f"surrounding text that it occurs once")
    changed = text.replace(old, new, 1)
    before: list[str] = []
    if is_config:
        try:
            load(cfg.root, text=changed)
        except ConfigError as why:
            raise Refused(f"luria refuses the edit: {why}") from None
    else:
        before = findings(scheme, rel, text)
        after = findings(scheme, rel, changed)
        introduced = [f for f in after if f not in before]
        if introduced:
            raise Refused("luria refuses the edit:\n" + "\n".join(introduced))
    writes.write_text(target, changed)
    if is_config:
        from .config import reset
        reset()
    answer = {"path": rel, "replaced": 1,
              "line": text[: text.index(old)].count("\n") + 1,
              "findings": before,
              "note": "written to the working tree, not committed. The "
                      "document's own checks passed; run `luria lint` for "
                      "the checks that read the whole record"
                      + (", and mantle's publish to see the generated files "
                         "it feeds" if not is_config else "")}
    if code := code_of(target):
        answer["code"] = code
    return answer
