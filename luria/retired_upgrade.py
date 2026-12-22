# luria/retired_upgrade.py
"""`luria upgrade retired-citations`: the built-in citation check, declared.

Up to this version, `retired-citations` was a class luria computed for
every record: a citation, from any scanned file, of a document whose status
was neither its scheme's `active` word nor one of its `also_citable` words,
unless an `inactive-ok:` directive excused the site. No status word has
built-in meaning now (ADR-167), so the class has left core. A record that
relied on it runs this, which writes the same check as configuration the
record owns:

    roles:
      scanned: {scanned: true}
    schemes:
      ADR:
        fields:
          status:
            groups:
              citable: {tags: [Active]}
    patterns:
      retired-citations:
        match: (w:scanned)-[:CITES]->(r:ADR|DP WHERE NOT r.status IN citable)
        report: true

The pattern takes the class's name, so `lint.fail_on`, `mute` and
`baseline` entries naming it still name it. A baseline now counts the
pattern's rows, one per (file, code) pair, where the class counted one row
per cited document: the upgrade says so when the record has one.

**Acknowledgements.** Each `inactive-ok: X` becomes `pattern-ok:
retired-citations X`, keeping its scope, `until` and reason. A
`pattern-ok` answers for a (file, code) pair, where `inactive-ok` answered
for the lines it governed. So a code is carried over only where every site
of it in that file was excused. Where some site was not, the built-in
reported that pair, and the pattern must too: the code is dropped from the
directive, and a directive left naming nothing is removed. The upgrade
lists each dropped code.

The check is judged by one thing: the pattern's rows afterwards are the
(file, code) pairs the built-in reported before (`legacy_rows`). The run
prints both counts.

What the record then does with it is its own business. Most will narrow
it: leave `Proposed` out, which the pending report already covers, and add
the successor exception (`WHERE NOT (w)-[:CITES]->(s)<-[:superseded_by]-(r)`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import writes, yaml_edit
from .config import CONFIG_NAME

NAME = "retired-citations"
ROLE = "scanned"
GROUP = "citable"
ROLE_BLURB = ("every file the reference scan reads, as the built-in "
              "citation check did")
GROUP_BLURB = ("the statuses a citation may lean on — what the built-in "
               "citation check read from `active` and `also_citable`")
PATTERN_BLURB = ("a citation of a document whose status is not `citable`, "
                 "from any scanned file — the built-in check, as it was")
_OLD = "inactive-ok"


@dataclass
class Plan:
    text: str = ""
    config_changed: bool = False
    # path → its rewritten text
    files: dict[Path, str] = field(default_factory=dict)
    converted: int = 0
    # (file, code) the built-in reported loud, so the directive drops it
    dropped: list[tuple[str, str]] = field(default_factory=list)
    # (file:line, token): arguments `inactive-ok` never read as a code, so
    # never excused anything — carried over as written, and said
    unread: list[tuple[str, str]] = field(default_factory=list)
    before: int = 0
    baseline: int | None = None

    @property
    def changed(self) -> bool:
        return self.config_changed or bool(self.files)


def legacy_rows() -> set[tuple[str, str]]:
    """The (node, code) pairs the built-in class reported for the current
    record: a citation of a document that is not citable, at a site no
    acknowledgement excused. A node is the citing document's code, or the
    file's path when it is not a document — as a pattern's row names it."""
    from . import ref_status
    from .config import current
    cfg = current()
    docs = ref_status.load_docs()
    own = {d.path: d.code for d in docs.values()}
    out = set()
    for code, sites in ref_status.scan().cited.items():
        if docs[code].citable:
            continue
        for site in sites:
            if site.excused_by is None:
                out.add((own.get(site.path) or cfg.rel(site.path), code))
    return out


def _match(prefixes: list[str]) -> str:
    return (f"(w:{ROLE})-[:CITES]->"
            f"(r:{'|'.join(prefixes)} WHERE NOT r.status IN {GROUP})")


def _config_text(original: str, schemes: dict) -> tuple[str, bool]:
    """`original` with the role, the groups and the pattern declared, and
    whether anything was added. Refuses a declaration that is already there
    and says something else, rather than overwriting it."""
    data = yaml_edit.load(original)
    base: tuple[str, ...] = ("luria",) if isinstance(
        data.get("luria"), dict) else ()
    top = yaml_edit.at(data, base) if base else data
    if NAME in (top.get("patterns") or {}):
        return original, False
    roles = top.get("roles") or {}
    if ROLE in roles and not (isinstance(roles[ROLE], dict)
                              and roles[ROLE].get("scanned") is True):
        raise SystemExit(f"luria upgrade {NAME}: roles.{ROLE} is already "
                         f"declared, and not as `scanned: true` — rename it, "
                         f"then run this again")
    prefixes = []
    for prefix, scheme in schemes.items():
        if not scheme.dir:
            continue
        prefixes.append(prefix)
        words = [scheme.active, *scheme.also_citable]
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
    if ROLE not in roles:
        yaml_edit.merge_into(data, {"roles": {ROLE: {
            "scanned": True, "blurb": ROLE_BLURB}}}, base)
    yaml_edit.merge_into(data, {"patterns": {NAME: {
        "match": _match(prefixes), "report": True,
        "blurb": PATTERN_BLURB}}}, base)
    return yaml_edit.dump(data), True


def _rewrite(text: str, ann, keep: set[str]) -> str:
    """`text` with the directive renamed `pattern-ok`, naming the pattern
    and only `keep` of its codes, or removed when it would name none. The
    directive's head and comment are found as `luria ack` finds them, so
    the two writers agree on where a directive is."""
    from . import ack, ref_status
    m = ack._head(text, ann)
    if m is None:                                   # pragma: no cover
        return text
    if not keep:
        return ack._without(text, *ack._comment_extent(text, m.start()))
    raw = m.group("args")
    tokens = [t for t in re.split(r"[,\s]+", raw) if t]
    codes = [t for t in tokens if (found := ref_status._codes(t)[0])
             and found <= keep]
    rest = [t for t in tokens if not ref_status._codes(t)[0]]
    scope = text[m.start():m.start("args")].rstrip(":")[len(_OLD):]
    head = f"pattern-ok{scope}: {NAME} {', '.join(codes)}"
    if rest:
        head += " " + " ".join(rest)
    return text[:m.start()] + head + text[m.end("args"):]


def plan(root: Path) -> Plan:
    from . import ref_status
    from .config import load, rooted
    original = (root / CONFIG_NAME).read_text(encoding="utf-8")
    # The record may not load as it stands: `fail_on: [retired-citations]`
    # names a class that is gone until the pattern declares it. So it is
    # read through the text it is about to get.
    first = load(root, text=_strip_class(original))
    text, changed = _config_text(original, first.schemes)
    found = Plan(text=text, config_changed=changed)
    with rooted(root, text):
        cfg = load(root, text=text)
        found.before = len(legacy_rows())
        found.baseline = cfg.baseline.get(NAME)
        scan = ref_status.scan()
        docs = ref_status.load_docs()
        loud = {(c.path, code) for code, sites in scan.cited.items()
                if not docs[code].citable
                for c in sites if c.excused_by is None}
        edits: dict[Path, list] = {}
        for ann in scan.annotations:
            if ann.kind != _OLD or ann.problem:
                continue
            path = ann.directive.path
            keep = {c for c in ann.codes if (path, c) not in loud}
            edits.setdefault(path, []).append((ann, keep))
            found.converted += 1
            found.dropped += [(cfg.rel(path), c)
                              for c in sorted(ann.codes - keep)]
            found.unread += [(f"{cfg.rel(path)}:{ann.directive.line}", t)
                             for t in ann.directive.args
                             if not ref_status._codes(t)[0]]
        for path, anns in edits.items():
            text_of = path.read_text(encoding="utf-8")
            # Bottom-up, so an edit never moves an offset still to be used.
            for ann, keep in sorted(anns, key=lambda a: -a[0].directive.span[0]):
                text_of = _rewrite(text_of, ann, keep)
            found.files[path] = text_of
    # luria.yaml can carry directives of its own. Their offsets are into the
    # text on disk, so they are rewritten there and the config's edits made
    # on the result: written as two files, the second write would put the
    # old config back over the new one.
    own = (root / CONFIG_NAME).resolve()
    for path in list(found.files):
        if path.resolve() == own:
            rewritten = found.files.pop(path)
            found.text, _ = _config_text(rewritten, first.schemes)
            found.config_changed = found.text != original
    return found


def _strip_class(text: str) -> str:
    """`text` without the class's name in the lint dials, so the record
    loads to read its schemes. Only the schemes are read from it."""
    data = yaml_edit.load(text)
    base = ("luria",) if isinstance(data.get("luria"), dict) else ()
    lint = yaml_edit.at(data, (*base, "lint"))
    if not lint:
        return text
    for key in ("fail_on", "mute"):
        if isinstance(lint.get(key), list) and NAME in lint[key]:
            lint[key] = [k for k in lint[key] if k != NAME]
    if isinstance(lint.get("baseline"), dict):
        lint["baseline"].pop(NAME, None)
    return yaml_edit.dump(data)


def pending(root: Path) -> bool:
    """Whether this record had something for the built-in check to report
    or excuse, and has not declared its own."""
    try:
        found = plan(root)
    except (Exception, SystemExit):
        return False
    return found.config_changed and bool(found.before or found.converted)


def run(root: Path, dry_run: bool) -> None:
    found = plan(root)
    if not found.changed:
        print(f"{NAME}: nothing to do — `patterns.{NAME}` is declared")
        return
    print(f"  the built-in check reported {found.before} (file, code) "
          f"pair(s) here; `patterns.{NAME}` is written to report the same "
          f"ones — `luria lint` lists them under `{NAME}`")
    print(f"  {found.converted} `{_OLD}` directive(s) rewritten as "
          f"`pattern-ok: {NAME}`")
    for where, code in found.dropped:
        print(f"  {where}: {code} dropped from its directive — a site of it "
              f"there was never excused, so the pair stays a finding")
    for where, token in found.unread:
        print(f"  {where}: `{token}` was never read as a code by "
              f"`{_OLD}`, so it excused nothing; it is carried over as "
              f"written, and `stale-directives` now reports it")
    if found.baseline is not None:
        print(f"  lint.baseline.{NAME} is {found.baseline}: it counted cited "
              f"documents, and now counts (file, code) pairs ({found.before})")
    if dry_run:
        print(f"  would write {CONFIG_NAME}")
        for path in found.files:
            print(f"  would write {path.relative_to(root)}")
        return
    if found.config_changed:
        writes.write_text(root / CONFIG_NAME, found.text)
        print(f"  wrote {CONFIG_NAME}")
    for path, text in found.files.items():
        writes.write_text(path, text)
    if found.files:
        print(f"  rewrote {len(found.files)} file(s)")
