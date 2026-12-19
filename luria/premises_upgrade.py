# luria/premises_upgrade.py
"""`luria upgrade retired-premises`: the built-in reliance check, declared.

Up to this version, `unbounded-acknowledgements` was a class luria computed
for every record with `reliance:`. It flagged an acknowledgement of a retired
document that the acknowledging document depends on, when it carried no
`until`. "Retired" was built-in words: not the scheme's `active`, and not
`Proposed` or `Deferred`. No status word has built-in meaning now (ADR-167),
so the class has left core. A record that relied on it runs this, which
writes the check as configuration the record owns:

    schemes:
      CLAIM:
        fields:
          status:
            groups:
              retired: {tags: [Superseded, Rejected]}
    patterns:
      retired-premises:
        match: (d:CLAIM|ARG)-[:rests_on|grounds]->(p:CLAIM|LIT WHERE p.status IN retired)
        report: true
        acknowledgement: dated

The holders are the schemes that declare a `reliance` field, and the targets
are the schemes those fields hold. Each variant follows the fields its own
scheme declares (ADR-167), so the alternation needs no field per scheme.

The pattern reports what #448 asked for: every dependence on a retired
premise that no dated `pattern-ok` answers for. The class saw only the
acknowledgements, so a dependence nobody had acknowledged was no finding at
all. The pattern is stricter, and the run prints its row count.

**Acknowledgements.** A `pattern-ok` in a dependent that names one of its
retired premises gets the pattern's name too, so a dated one goes on
answering. An undated one is reported stale — the row the class reported.

**Dials.** Entries naming the class move to the pattern. A `fail_on` whose
pattern has rows becomes a `baseline` at that count, so the record's CI holds
the line without failing on findings the class never showed. The run says
so.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import writes, yaml_edit
from .config import CONFIG_NAME

NAME = "retired-premises"
OLD = "unbounded-acknowledgements"
GROUP = "retired"
# What the built-in read as undecided rather than retired.
UNDECIDED = ("Proposed", "Deferred")
GROUP_BLURB = ("out of force and decided — what the built-in reliance check "
               "read as retired: not `active`, not Proposed or Deferred")
PATTERN_BLURB = ("a dependence on a retired premise, which a dated "
                 "acknowledgement may answer for and an undated one may not")
_HEAD = re.compile(r"(pattern-ok(?:-[a-z]+)?:\s*)")


@dataclass
class Plan:
    text: str = ""
    config_changed: bool = False
    files: dict[Path, str] = field(default_factory=dict)
    carried: int = 0
    rows: int = 0
    # Dial changes, said as they are made.
    notes: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return self.config_changed or bool(self.files)


def _retired_words(scheme) -> list[str]:
    return [w for w in scheme.statuses
            if w != scheme.active and w not in UNDECIDED]


def _shape(cfg) -> tuple[list[str], list[str], list[str]]:
    """The holder schemes, the reliance fields in declared order, and the
    target schemes with a retired word, each in scheme order."""
    fields = list(cfg.reliance)
    holders, aimed = [], set()
    for prefix, scheme in cfg.schemes.items():
        mine = [r for r in scheme.references if r.field in fields]
        if mine:
            holders.append(prefix)
        for ref in mine:
            aimed |= (set(cfg.schemes) if "*" in ref.scheme
                      else set(ref.scheme))
    targets = [p for p, s in cfg.schemes.items()
               if p in aimed and s.dir and _retired_words(s)]
    return holders, fields, targets


def _match(holders, fields, targets) -> str:
    return (f"(d:{'|'.join(holders)})-[:{'|'.join(fields)}]->"
            f"(p:{'|'.join(targets)} WHERE p.status IN {GROUP})")


def _config_text(original: str, cfg) -> tuple[str, bool]:
    data = yaml_edit.load(original)
    base: tuple[str, ...] = ("luria",) if isinstance(
        data.get("luria"), dict) else ()
    top = yaml_edit.at(data, base) if base else data
    if NAME in (top.get("patterns") or {}):
        return original, False
    holders, fields, targets = _shape(cfg)
    if not (holders and targets):
        return original, False
    for prefix in targets:
        scheme = cfg.schemes[prefix]
        words = _retired_words(scheme)
        mine = {g.name: g for g in scheme.tag_groups if g.field == "status"}
        if GROUP in mine:
            if mine[GROUP].tags != frozenset(words):
                raise SystemExit(
                    f"luria upgrade {NAME}: {prefix} already declares a "
                    f"`{GROUP}` status group, with "
                    f"{', '.join(sorted(mine[GROUP].tags))} — the built-in "
                    f"check read {', '.join(words)}; rename the group, then "
                    f"run this again")
            continue
        yaml_edit.merge_into(data, {"fields": {"status": {"groups": {GROUP: {
            "tags": words, "blurb": GROUP_BLURB}}}}},
            (*base, "schemes", prefix))
    yaml_edit.merge_into(data, {"patterns": {NAME: {
        "match": _match(holders, fields, targets), "report": True,
        "acknowledgement": "dated", "blurb": PATTERN_BLURB}}}, base)
    return yaml_edit.dump(data), True


def _dials(text: str, rows: int) -> tuple[str, list[str]]:
    """`text` with the class's dial entries carried to the pattern."""
    data = yaml_edit.load(text)
    base = ("luria",) if isinstance(data.get("luria"), dict) else ()
    lint = yaml_edit.at(data, (*base, "lint"))
    notes: list[str] = []
    if not lint:
        return text, notes
    if isinstance(lint.get("mute"), list) and OLD in lint["mute"]:
        lint["mute"] = [NAME if k == OLD else k for k in lint["mute"]]
        notes.append(f"lint.mute: {OLD} is now {NAME}")
    baseline = lint.get("baseline")
    if isinstance(baseline, dict) and OLD in baseline:
        was = baseline.pop(OLD)
        baseline[NAME] = rows
        notes.append(f"lint.baseline.{OLD} ({was}) is now "
                     f"lint.baseline.{NAME} ({rows}): it counted undated "
                     f"acknowledgements, and now counts unanswered "
                     f"dependences")
    if isinstance(lint.get("fail_on"), list) and OLD in lint["fail_on"]:
        if rows:
            lint["fail_on"] = [k for k in lint["fail_on"] if k != OLD]
            if not isinstance(lint.get("baseline"), dict):
                lint["baseline"] = {}
            lint["baseline"][NAME] = rows
            notes.append(f"lint.fail_on: {OLD} is now lint.baseline.{NAME} "
                         f"({rows}) — the pattern reports dependences the "
                         f"class never showed; lower it as they are answered")
        else:
            lint["fail_on"] = [NAME if k == OLD else k
                               for k in lint["fail_on"]]
            notes.append(f"lint.fail_on: {OLD} is now {NAME}")
    return yaml_edit.dump(data), notes


def _naming(path: Path, text: str, premises: set[str]):
    """The `pattern-ok` directives in `text` naming one of `premises`."""
    from . import directives, pattern_report
    if pattern_report.ACK not in text:
        return []
    return [d for d in directives.find(path, text, {pattern_report.ACK})
            if pattern_report._parts(d)[1] & premises]


def plan(root: Path) -> Plan:
    from . import pattern_report, pattern_rules, reliance, ref_status
    from .config import load, rooted
    original = (root / CONFIG_NAME).read_text(encoding="utf-8")
    first = load(root, text=original)
    text, changed = _config_text(original, first)
    found = Plan(text=text, config_changed=changed)
    if not changed:
        return found
    # The acknowledgements this carries are `pattern-ok` directives. Until
    # the citation upgrade has run they are `inactive-ok`, so running this
    # first would carry none of them and report their dependences, and the
    # citation upgrade would then rewrite them for its own pattern only.
    from . import retired_upgrade
    if retired_upgrade.plan(root).converted:
        raise SystemExit(
            f"luria upgrade {NAME}: this record's `inactive-ok` directives "
            f"are not yet `pattern-ok`, so their acknowledgements would not "
            f"carry — run `luria upgrade retired-citations` first")
    with rooted(root, original):
        docs = ref_status.load_docs()
        retired = {c for c, d in docs.items()
                   if d.status in _retired_words(
                       first.schemes[c.rsplit("-", 1)[0]])}
        premises: dict[str, set[str]] = {}
        for dependent, premise, _ in reliance.relies():
            if premise in retired and dependent in docs:
                premises.setdefault(dependent, set()).add(premise)
        dated: dict[str, set[str]] = {}
        for dependent, mine in premises.items():
            path = docs[dependent].path
            body = path.read_text(encoding="utf-8")
            hits = _naming(path, body, mine)
            for d in hits:
                if d.expires is not None:
                    dated.setdefault(dependent, set()).update(
                        pattern_report._parts(d)[1])
            hits = [d for d in hits
                    if NAME not in pattern_report._parts(d)[0]]
            # Bottom-up, so an edit never moves an offset still to be used.
            for d in sorted(hits, key=lambda d: -d.span[0]):
                start, end = d.span
                body = (body[:start]
                        + _HEAD.sub(rf"\g<1>{NAME}, ", body[start:end], 1)
                        + body[end:])
                found.carried += 1
            if hits:
                found.files[path] = body
    with rooted(root, text):
        cfg = load(root, text=text)
        rows = pattern_rules.reported(cfg).get(NAME, [])
        found.rows = sum(1 for nodes in rows
                         if not set(nodes[1:]) & dated.get(nodes[0], set()))
    found.text, found.notes = _dials(text, found.rows)
    return found


def pending(root: Path) -> bool:
    """Whether this record has `reliance:` and has not declared the
    pattern."""
    try:
        return plan(root).config_changed
    except (Exception, SystemExit):
        return False


def run(root: Path, dry_run: bool) -> None:
    found = plan(root)
    if not found.changed:
        print(f"{NAME}: nothing to do — `patterns.{NAME}` is declared, or "
              f"the record has no `reliance:` for it to read")
        return
    print(f"  `patterns.{NAME}` reports {found.rows} dependence(s) on a "
          f"retired premise that no dated acknowledgement answers for — "
          f"`luria lint` lists them under `{NAME}`")
    print(f"  {found.carried} `pattern-ok` directive(s) naming a premise "
          f"now name `{NAME}` too")
    for note in found.notes:
        print(f"  {note}")
    if dry_run:
        print(f"  would write {CONFIG_NAME}")
        for path in found.files:
            print(f"  would write {path.relative_to(root)}")
        return
    writes.write_text(root / CONFIG_NAME, found.text)
    print(f"  wrote {CONFIG_NAME}")
    for path, text in found.files.items():
        writes.write_text(path, text)
    if found.files:
        print(f"  rewrote {len(found.files)} file(s)")
