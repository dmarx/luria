# luria/meanings_upgrade.py
"""`luria upgrade declared-meanings`: each built-in status meaning, declared.

Where a record declares nothing, three readers still fall back to a meaning
luria supplies (`builtin_meanings.py`, reported as `builtin-meanings`). This
writes the declaration each one stands for, so nothing the record reports
or renders changes:

    pending: undecided
    schemes:
      ADR:
        fields:
          status:
            groups:
              undecided: {tags: [Proposed, Deferred]}
              in_force: {tags: [Active]}
        references:
          superseded_by:
            required_when: {status: [Superseded]}

- **The pending report.** With `pending:` unset it reads `Proposed` and
  `Deferred`. The upgrade declares an `undecided` group on each scheme whose
  vocabulary holds either, and names it in `pending:`.
- **The successor rule.** Where the successor field states no status rule,
  the scheme's `retires_on` decides what retires a document. The upgrade
  writes that word as the field's `required_when`. A document in that status
  without a successor becomes a contract finding, so the run names each one.
- **`in_force=` in a view.** It reads the scheme's `active` word. The upgrade
  declares an `in_force` group holding that word (`not_in_force`, every other
  word, for `in_force=False`) and rewrites the call to
  `group={'status': 'in_force'}`.

It is judged by one thing: afterwards the pending report selects the same
documents, the successor rule retires on the same statuses, the views
render the same text, and `builtin-meanings` has no rows.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import writes, yaml_edit
from .builtin_meanings import (in_force_calls, pending_words, successors)
from .config import CONFIG_NAME
from .init import UNDECIDED_BLURB

NAME = "declared-meanings"
PENDING = "undecided"
BLURBS = {
    PENDING: UNDECIDED_BLURB,
    "in_force": "in force — what a view naming this group renders",
    "not_in_force": "not in force — every word but the one in force",
}
_FLAG = re.compile(r"\bin_force\s*=\s*(True|False)")


@dataclass
class Plan:
    text: str = ""
    config_changed: bool = False
    files: dict[Path, str] = field(default_factory=dict)
    # What the run says: each thing declared, and each it could not.
    notes: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return self.config_changed or bool(self.files)


def _group(data, base, scheme, prefix: str, name: str, words: list[str],
           notes: list[str]) -> None:
    """Declare status group `name` on `prefix`, reusing one that holds the
    same words and refusing one that holds others."""
    mine = {g.name: g for g in scheme.tag_groups if g.field == "status"}
    if name in mine:
        if mine[name].tags != frozenset(words):
            raise SystemExit(
                f"luria upgrade {NAME}: {prefix} already declares a "
                f"`{name}` status group, with "
                f"{', '.join(sorted(mine[name].tags))} — the built-in "
                f"reading is {', '.join(words)}; rename the group, then run "
                f"this again")
        return
    yaml_edit.merge_into(data, {"fields": {"status": {"groups": {name: {
        "tags": words, "blurb": BLURBS[name]}}}}}, (*base, "schemes", prefix))
    notes.append(f"schemes.{prefix}: status group `{name}`: "
                 f"{', '.join(words)}")


def _orphans(scheme, field_name: str, word: str) -> list[str]:
    """The documents in status `word` that hold no `field_name`: what the
    new rule makes a contract finding."""
    from .views import _scheme_documents
    return [a.code for a in _scheme_documents(scheme)
            if a.status_value == word and not a.meta.get(field_name)]


def plan(root: Path) -> Plan:
    from .config import load, rooted
    from .statuses import vocabulary
    original = (root / CONFIG_NAME).read_text(encoding="utf-8")
    cfg = load(root, text=original)
    found = Plan(text=original)
    data = yaml_edit.load(original)
    base: tuple[str, ...] = ("luria",) if isinstance(
        data.get("luria"), dict) else ()
    notes = found.notes

    if words := pending_words(cfg):
        for prefix, ws in words.items():
            _group(data, base, cfg.schemes[prefix], prefix, PENDING, ws,
                   notes)
        yaml_edit.merge_into(data, {"pending": PENDING}, base)
        notes.append(f"pending: {PENDING}")
        found.config_changed = True

    with rooted(root, original):
        for s in successors(cfg):
            if not s.declared:
                notes.append(f"schemes.{s.prefix}: `{s.field}` is not a "
                             f"reference {s.prefix} declares, so there is "
                             f"nowhere to write its rule — declare it with "
                             f"`required_when: {{status: [{s.word}]}}`")
                continue
            yaml_edit.merge_into(data, {"references": {s.field: {
                "required_when": {"status": [s.word]}}}},
                (*base, "schemes", s.prefix))
            notes.append(f"schemes.{s.prefix}.references.{s.field}: "
                         f"required_when status {s.word}")
            for code in _orphans(cfg.schemes[s.prefix], s.field, s.word):
                notes.append(f"{code} is {s.word} and names no `{s.field}`, "
                             f"which the rule now requires")
            found.config_changed = True

    calls: dict[Path, list] = {}
    for c in in_force_calls(cfg):
        calls.setdefault(c.path, []).append(c)
    for path, mine in calls.items():
        text = path.read_text(encoding="utf-8")
        for c in sorted(mine, key=lambda c: -c.start):
            scheme = cfg.schemes.get(c.prefix)
            where = f"{cfg.rel(path)}:{c.line}"
            call = text[c.start:c.end]
            if scheme is None or "group=" in call:
                notes.append(f"{where}: `in_force=` left as written — "
                             + ("no such scheme" if scheme is None else
                                "the call already names a group"))
                continue
            name = "in_force" if c.flag else "not_in_force"
            words = ([scheme.active] if c.flag else
                     [w for w in vocabulary(scheme) if w != scheme.active])
            _group(data, base, scheme, c.prefix, name, words, notes)
            text = (text[:c.start]
                    + _FLAG.sub(f"group={{'status': '{name}'}}", call, 1)
                    + text[c.end:])
            found.config_changed = True
        found.files[path] = text
        notes.append(f"{cfg.rel(path)}: `in_force=` rewritten as a group")

    if found.config_changed:
        found.text = yaml_edit.dump(data)
    found.notes = list(dict.fromkeys(notes))
    return found


def pending(root: Path) -> bool:
    try:
        return plan(root).changed
    except (Exception, SystemExit):
        return False


def run(root: Path, dry_run: bool) -> None:
    found = plan(root)
    if not found.changed:
        print(f"{NAME}: nothing to do — the record declares every status "
              f"meaning luria reads")
        return
    for note in found.notes:
        print(f"  {note}")
    if dry_run:
        if found.config_changed:
            print(f"  would write {CONFIG_NAME}")
        for path in found.files:
            print(f"  would write {path.relative_to(root)}")
        return
    if found.config_changed:
        writes.write_text(root / CONFIG_NAME, found.text)
        print(f"  wrote {CONFIG_NAME}")
    for path, text in found.files.items():
        writes.write_text(path, text)
        print(f"  wrote {path.relative_to(root)}")
