# luria/value_views.py
"""`luria upgrade value-views`: declare the views that render the value
pages a record had before they became views' alone (ADR-147).

Up to 1.23.0, `luria index` wrote a page per value of every field a
scheme's index groups by, at `<view>/<field>/<value>.md`, whether or not
the project wanted one; `schemes.X.templates: {value: PATH}` only chose
the template. Now a value page exists only because a view renders it:

    views:
      note-tags:
        template: luria:scheme-value.md.j2
        each: NOTE.tags
        output: docs/notes/tags/{term}.md

This writes one such view per grouped field that has none, at the path
the page had, with the scheme's `templates.value` as its template where it
named one, and removes the `templates:` key, which the new version
refuses. A record that does not want the pages back does not run it: the
next `luria index` deletes them as orphans of the directories it owns.

Only lines are added and the `templates:` lines removed, so the rest of the
file is left as written. The result is loaded before anything is written.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import writes, yaml_edit
from .config import CONFIG_NAME

TEMPLATE = "luria:scheme-value.md.j2"


@dataclass
class Plan:
    text: str
    views: dict[str, dict] = field(default_factory=dict)
    dropped: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.views or self.dropped)


def _without_templates(text: str) -> tuple[str, list[str]]:
    """`text` with every `schemes.X.templates` block cut out, and which."""
    data = yaml_edit.load(text)
    lines = text.splitlines(keepends=True)
    cuts, dropped = [], []
    for prefix, spec in (data.get("schemes") or {}).items():
        if isinstance(spec, dict) and "templates" in spec:
            start, end = yaml_edit.span(data, ("schemes", str(prefix), "templates"))
            cuts.append((start, len(lines) if end is None else end))
            dropped.append(str(prefix))
    for start, end in sorted(cuts, reverse=True):
        del lines[start:end]
    return "".join(lines), dropped


def _with_views(text: str, views: dict[str, dict]) -> str:
    """`text` with `views` added at the end of its `views:` table, or as a
    new table at the end of the file."""
    if not views:
        return text
    data = yaml_edit.load(text)
    lines = text.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    block = yaml_edit.dump(views)
    if isinstance(data.get("views"), dict) and data["views"]:
        _, end = yaml_edit.span(data, ("views",))
        end = len(lines) if end is None else end
        while end - 1 > 0 and (not lines[end - 1].strip()
                               or lines[end - 1].lstrip().startswith("#")):
            end -= 1
        column = min(col for here, _, col in yaml_edit.keys(data)
                     if here[:-1] == ("views",))
        indent = " " * column
        lines.insert(end, "".join(indent + line if line.strip() else line
                                  for line in block.splitlines(keepends=True)))
        return "".join(lines)
    if "views" in data:                    # `views:` with nothing under it
        start, end = yaml_edit.span(data, ("views",))
        del lines[start:len(lines) if end is None else end]
    # At the document's own top-level indent: a config may be indented
    # throughout, and a key at column 0 after it would not parse.
    top = min((col for here, _, col in yaml_edit.keys(data) if len(here) == 1),
              default=0)
    body = "".join(" " * (top + 2) + line if line.strip() else line
                   for line in block.splitlines(keepends=True))
    return "".join(lines) + " " * top + "views:\n" + body


def plan(root: Path) -> Plan:
    from .config import load
    original = (root / CONFIG_NAME).read_text(encoding="utf-8")
    text, dropped = _without_templates(original)
    chosen = {prefix: str(((yaml_edit.load(original).get("schemes") or {})
                           .get(prefix) or {}).get("templates", {}).get("value")
                          or TEMPLATE)
              for prefix in dropped}
    cfg = load(root, text=text)
    taken = set(cfg.views)
    found = Plan(text=text, dropped=dropped)
    for scheme in cfg.schemes.values():
        if scheme.render != "index":
            continue
        for name in scheme.grouped_fields:
            if cfg.value_view(scheme.prefix, name) is not None:
                continue
            key = f"{scheme.prefix.lower()}-{name.replace('_', '-')}"
            while key in taken:
                key += "-pages"
            taken.add(key)
            found.views[key] = {
                "template": chosen.get(scheme.prefix, TEMPLATE),
                "each": f"{scheme.prefix}.{name}",
                "output": f"{cfg.rel(scheme.vocab_dir(name))}/{{term}}.md",
            }
    found.text = _with_views(text, found.views)
    load(root, text=found.text)            # refuse to write what won't load
    return found


def pending(root: Path) -> bool:
    try:
        return plan(root).changed
    except Exception:
        return False


def run(root: Path, dry_run: bool) -> None:
    found = plan(root)
    if not found.changed:
        print("value-views: nothing to do — every grouped field's pages are "
              "a view's")
        return
    for prefix in found.dropped:
        print(f"  schemes.{prefix}.templates: folded into its views")
    for key, spec in found.views.items():
        print(f"  views.{key}: {spec['each']} → {spec['output']}")
    if dry_run:
        print(f"  would write {CONFIG_NAME}")
        return
    writes.write_text(root / CONFIG_NAME, found.text)
    print(f"  wrote {CONFIG_NAME}")
