# luria/bundles_upgrade.py
"""`luria upgrade check-bundles` — write into a record's config the file
sets luria used to hard-code, as roles and the bundles they name
(ADR-182, removed at parity).

Until this release luria read four lists fixed in its code: the sources
(`doc_files()`), the sources plus `code.globs`, the reference scan's own
set, and `.github/workflows/*.y*ml`. The upgrade states each as bundles and
roles, so the record's lint finds what it found before, file for file, and
deletes `code.globs`, which the loader then refuses by name.

Nothing here goes through `config.load()`: the config this repairs is the
one the loader refuses.
"""

from __future__ import annotations

REFUSAL = (
    "luria.yaml: code.globs: luria no longer reads this key. Which checks a "
    "file gets is its roles' bundles (`checks:` and `roles.X.checks`, "
    "ADR-182), and `code.globs` named files that got codes checked but "
    "not links. `luria upgrade check-bundles` writes a `code` role with "
    "those globs and the bundles that reproduce what luria checked, then "
    "deletes the key.")


def stale(parsed: dict) -> bool:
    """Whether a luria.yaml, as written, still sets `code.globs`."""
    code = parsed.get("code") if isinstance(parsed, dict) else None
    return isinstance(code, dict) and "globs" in code


import sys
from pathlib import Path

from . import writes, yaml_edit

CONFIG = "luria.yaml"

#: What luria read until this release, as bundles. `cited` is what the
#: reference scan reported; `code` is what `code.globs` files got; `prose`
#: is what the sources got; `workflow` is the one check workflow files got.
BUNDLES = {
    "cited": ["unresolved-codes", "foreign-temp-codes", "hand-written-urls"],
    "code": ["cited", "legacy-spellings", "split-codes"],
    "prose": ["code", "bare-references", "wikilinks", "broken-targets",
              "anchors"],
    "workflow": ["workflow-temp-codes"],
}

#: The files `doc_files()` named beside the record's own sources.
AGENT_FILES = ("README.md", "CLAUDE.md", "AGENTS.md", "CONTRIBUTING.md")

WORKFLOWS = ".github/workflows/*.y*ml"

#: mantle's publication. Its blurbs and comments cite the record, so the
#: `code` role names it: luria never read it, and a temporary code cited
#: there was neither reported nor renumbered (#510).
PUBLICATION = "views.yaml"


def _parsed(root: Path) -> dict:
    import yaml
    parsed = yaml.safe_load((root / CONFIG).read_text(encoding="utf-8")) or {}
    return parsed.get("luria", parsed)


def pending(root: Path) -> bool:
    """Whether the record still sets `code.globs` or binds no check."""
    parsed = _parsed(root)
    return stale(parsed) or not parsed.get("checks")


def plan(root: Path, text: str) -> tuple[str, list[str]]:
    """luria.yaml with today's file sets written as bundles and roles, and
    a line for each thing it wrote. An agent file luria or mantle generates
    is left out, as `doc_files()` left it out: which ones are is the
    upgraded config's to say, so it is planned, loaded, and planned again."""
    from . import config as config_module
    first, _ = _plan(root, text, frozenset())
    cfg = config_module.load(root, text=first)
    generated = frozenset(n for n in AGENT_FILES
                          if cfg.is_generated(root / n))
    return _plan(root, text, generated)


def _plan(root: Path, text: str, generated: frozenset[str]
          ) -> tuple[str, list[str]]:
    doc = yaml_edit.load(text)
    config = doc.get("luria", doc) if isinstance(doc.get("luria"), dict) else doc
    said: list[str] = []
    roles = config.get("roles")
    if roles is None:
        config["roles"] = roles = yaml_edit.load("{}")
    clash = sorted({"sources", "code", "workflows"} & set(roles))
    checks = config.get("checks") or {}
    if clash or set(BUNDLES) & set(checks):
        names = clash + sorted(set(BUNDLES) & set(checks))
        raise SystemExit(
            f"luria upgrade check-bundles: luria.yaml already names "
            f"{', '.join(names)}, which the upgrade would write — rename "
            f"them and run it again")
    # A role that names paths got the reference scan's checks.
    for name, spec in roles.items():
        if isinstance(spec, dict) and spec.get("scanned"):
            continue
        if isinstance(spec, dict) and spec.get("checks"):
            continue
        if not isinstance(spec, dict):
            # The list form is the role's paths; the table form says more.
            paths = [spec] if isinstance(spec, str) else list(spec)
            roles[name] = spec = yaml_edit.load(yaml_edit.dump({"paths": paths}))
        spec["checks"] = "cited"
        said.append(f"roles.{name}: checks: cited")

    agents = [n for n in AGENT_FILES
              if (root / n).is_file() and n not in generated]
    new: dict = {"sources": {"sources": True, "paths": agents, "checks": "prose"}}
    code = config.get("code") or {}
    globs = list(code.get("globs") or []) if isinstance(code, dict) else []
    publication = [PUBLICATION] if (
        (root / PUBLICATION).is_file()
        and not any(root / PUBLICATION in root.glob(str(g)) for g in globs)
    ) else []
    if globs or publication:
        new["code"] = {"paths": globs + publication, "checks": "code"}
    workflow = any(root.glob(WORKFLOWS))
    if workflow:
        new["workflows"] = {"paths": [WORKFLOWS], "checks": "workflow"}
    # The new roles go first, in the order luria read the lists.
    rebuilt = yaml_edit.load(yaml_edit.dump(new))
    if globs:
        rebuilt["code"]["paths"] = _carried(code)
        rebuilt["code"]["paths"].extend(publication)
    for key, value in roles.items():
        rebuilt[key] = value
    for key in list(roles):
        del roles[key]
    for key, value in rebuilt.items():
        roles[key] = value
    for name in new:
        said.append(f"roles.{name}: {new[name]['checks']}")

    bundles = {k: v for k, v in BUNDLES.items() if k != "workflow" or workflow}
    config["checks"] = yaml_edit.load(yaml_edit.dump(bundles))
    said.append("checks: " + ", ".join(bundles))
    if isinstance(code, dict) and "globs" in code:
        yaml_edit.delete(code, "globs")
        if not code:
            yaml_edit.delete(config, "code")
        said.append("deleted code.globs")
    return yaml_edit.dump(doc), said


def _carried(code) -> object:
    """`code.globs` itself, as the code role's paths, so a comment written
    between its globs (luria's own config explains two) moves with them.
    ruamel holds a comment on the item above it, so the one after the last
    glob is about the key that follows: it stays in `code`, where `delete`
    re-homes it."""
    globs = code["globs"]
    last = len(globs) - 1
    held = globs.ca.items.pop(last, None)
    if held and held[0] is not None:
        slot = code.ca.items.setdefault("globs", [None, None, None, None])
        slot[2] = held[0]
    for item in globs.ca.items.values():
        token = item[0]
        if token is not None:
            token.value = "".join(
                f"    {line.strip()}\n" if line.strip() else "\n"
                for line in token.value.splitlines())
            if not token.value.startswith("\n"):
                token.value = "\n" + token.value
    return globs


def run(root: Path, dry_run: bool = False) -> None:
    path = root / CONFIG
    if not pending(root):
        print("luria upgrade check-bundles: nothing to write — the record "
              "binds its checks and sets no code.globs")
        return
    text, said = plan(root, path.read_text(encoding="utf-8"))
    for line in said:
        print(f"  {line}")
    if dry_run:
        print("(dry run: nothing written)")
        return
    writes.write_text(path, text)
    print(f"wrote {CONFIG}: the file sets luria read are now its roles and "
          f"bundles (ADR-182)", file=sys.stderr)
