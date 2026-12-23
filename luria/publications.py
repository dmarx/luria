# luria/publications.py
"""Publications: what is rendered from the record, apart from what it is.

    publications:
    - record/publications.d/*.yaml

Each file names the built-in renderers it runs, declares its own `views:`
in the grammar of ADR-130, and either writes into the tree (committed) or
under a directory of its own (`out:`, a build publication). luria.yaml
keeps the record and the addresses its documents render at, because the
links written into the sources are computed from those (ADR-055).

A config without `publications:` is read as one implicit, committed
publication named `default` that runs every renderer over luria.yaml's own
`views:`: what luria did before publications existed.

The rest of luria reads one `Config`. The loaded one carries the union of
the committed publications — their views as `Config.views`, their renderers
as `Config.renders` — so the lint sees every committed view and nothing
else. `selected(names)` makes a narrower config current for the length of a
block, which is how `luria index --publication NAME` renders one
publication with the same code that renders all of them.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

import yaml

# The built-in renderers a publication can run, each at the addresses
# luria.yaml gives. Views are not among them: a publication's own `views:`
# say which of those it renders.
RENDERERS = {
    "indexes": "scheme indexes and documents (`render:` index or document)",
    "books": "journal books (`journals.NAME.output`)",
    "chains": "chain documents (`chains.NAME.output`)",
    "patterns": "pattern pages (`patterns.NAME.output`)",
    "reports": "the status reports (`paths.reports`)",
    "record": "the record description, and the configuration reference "
              "where the schema lives",
    "readme": "the marked regions of README.md",
}
DEFAULT = "default"
KEYS = ("name", "renders", "views", "out")
UPGRADE = "luria upgrade publications"


@dataclass(frozen=True)
class Publication:
    name: str
    renders: frozenset[str]
    # Name → View, in the grammar of `views:`, pattern pages included when
    # `patterns` is among the renderers.
    views: dict
    # None: written into the tree and committed. A directory: every output
    # is written under it, mirroring its path in the tree, and nothing in
    # the tree changes.
    out: Path | None = None
    # The file it was read from; None for the implicit publication.
    path: Path | None = None

    @property
    def committed(self) -> bool:
        return self.out is None

    @property
    def lock(self) -> Path | None:
        """Where its pins are endorsed: beside its file, so two
        publications can pin views of the same name. None for the implicit
        publication, whose pins stay in `views.lock.json`."""
        return (self.path.with_name(self.path.stem + ".lock.json")
                if self.path else None)


def load(raw: dict, root: Path, parse_views: Callable[..., dict],
         patterns: dict) -> dict[str, Publication]:
    """Every publication the config declares, or the implicit one.

    `parse_views(spec, where, patterns)` is `config._views`, passed in
    because this module is imported by the config and cannot import it."""
    globs = raw.get("publications")
    if globs is None:
        return {DEFAULT: Publication(
            DEFAULT, frozenset(RENDERERS),
            parse_views(raw.get("views") or {}, "luria.yaml: views",
                        patterns))}
    if isinstance(globs, str):
        globs = [globs]
    if not isinstance(globs, list) or not all(isinstance(g, str)
                                              for g in globs):
        raise ValueError("luria.yaml: publications: a list of file globs, "
                         "relative to the project root")
    if raw.get("views"):
        raise ValueError(
            "luria.yaml: views: declared beside `publications:` — a view "
            "belongs to a publication, so move these into one "
            f"(`{UPGRADE}` writes record/publications.d/default.yaml from "
            "them)")
    files = sorted({p for g in globs for p in root.glob(g) if p.is_file()})
    if not files:
        raise ValueError(
            f"luria.yaml: publications: {', '.join(globs)} matches no file, "
            "so nothing would be rendered — and nothing rendered looks "
            "exactly like everything current")
    out: dict[str, Publication] = {}
    for path in files:
        pub = _one(path, root, parse_views, patterns)
        if pub.name in out:
            raise ValueError(
                f"luria.yaml: publications: {root_rel(path, root)} and "
                f"{root_rel(out[pub.name].path, root)} are both named "
                f"`{pub.name}`")
        out[pub.name] = pub
    return out


def root_rel(path: Path | None, root: Path) -> str:
    return path.relative_to(root).as_posix() if path else "luria.yaml"


def _one(path: Path, root: Path, parse_views, patterns) -> Publication:
    where = f"luria.yaml: publications: {root_rel(path, root)}"
    spec = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(spec, dict):
        raise ValueError(f"{where}: a mapping of {', '.join(KEYS)}")
    if unknown := sorted(set(spec) - set(KEYS)):
        raise ValueError(f"{where}: unknown key(s) {', '.join(unknown)} "
                         f"(a publication takes {', '.join(KEYS)})")
    renders = spec.get("renders") or []
    if not isinstance(renders, list):
        raise ValueError(f"{where}: renders: a list of renderer names")
    if unknown := sorted(set(map(str, renders)) - set(RENDERERS)):
        raise ValueError(f"{where}: renders: no renderer "
                         f"{', '.join(unknown)} (renderers: "
                         f"{', '.join(RENDERERS)})")
    renders = frozenset(map(str, renders))
    name = str(spec.get("name") or path.stem)
    pub = Publication(
        name=name, renders=renders, views={},
        out=root / str(spec["out"]) if spec.get("out") else None, path=path)
    views = parse_views(spec.get("views") or {}, f"{where}: views",
                        patterns if "patterns" in renders else None)
    views = {k: replace(v, _lock=pub.lock) for k, v in views.items()}
    if not views and not renders:
        raise ValueError(f"{where}: renders nothing — no `renders` and no "
                         "`views`")
    return replace(pub, views=views)


def committed_union(pubs: dict[str, Publication]) -> tuple[dict, frozenset]:
    """The views and renderers of every committed publication: what the
    lint reads as generated. Two committed publications may not declare a
    view of one name, since a pin, a finding and `luria views` name a view
    by it; two writing one path are refused by `config._check_rendered`."""
    return union([p for p in pubs.values() if p.committed])


def union(pubs: list[Publication]) -> tuple[dict, frozenset]:
    views: dict = {}
    owner: dict[str, str] = {}
    for pub in pubs:
        for name, view in pub.views.items():
            if name in views and not view.origin:
                raise ValueError(
                    f"luria.yaml: publications: `{name}` is a view of both "
                    f"{owner[name]} and {pub.name}; rename one")
            views[name] = view
            owner[name] = pub.name
    return views, frozenset().union(*(p.renders for p in pubs))


# The narrower config `selected` makes current, keyed by project root so a
# nested record rendered inside the block still reads its own.
OVERRIDE: dict[Path, object] = {}


def names(publication: str | list | tuple) -> list[str]:
    """`--publication a,b`, or Fire's list for a repeated flag."""
    if isinstance(publication, (list, tuple)):
        return [str(p) for p in publication if str(p)]
    return [p.strip() for p in str(publication or "").split(",") if p.strip()]


def pick(cfg, wanted: list[str]) -> list[Publication]:
    if missing := [n for n in wanted if n not in cfg.publications]:
        raise SystemExit(
            f"luria: no publication {', '.join(missing)} (publications: "
            f"{', '.join(sorted(cfg.publications))})")
    return [cfg.publications[n] for n in wanted]


@contextmanager
def selected(pubs: list[Publication]) -> Iterator[object]:
    """Make the config of just these publications current for the block."""
    from .config import current
    cfg = current()
    views, renders = union(pubs)
    narrow = replace(cfg, views=views, renders=renders)
    before = OVERRIDE.get(cfg.root)
    OVERRIDE[cfg.root] = narrow
    try:
        yield narrow
    finally:
        if before is None:
            OVERRIDE.pop(cfg.root, None)
        else:
            OVERRIDE[cfg.root] = before
