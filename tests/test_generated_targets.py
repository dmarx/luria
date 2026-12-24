# tests/test_generated_targets.py
"""`CLAUDE.md`'s "Generated files" list is written by mantle from what
luria says it writes: the schemes, journals, chains, views and fixed paths
a view template's record describes (mantle's record-meta `generated`). That
description is then a second account of what `luria index` writes, beside
the generators themselves, so this guards the property and not the list
(DP-003): every file the index writes lies at or under a path the
description names, as the list words it.
"""

from __future__ import annotations

from luria import adr_index, config, views


def named_paths() -> list[str]:
    """The paths CLAUDE.md's list names, as mantle words them from these facts."""
    cfg = config.current()
    record = views._Record(cfg.root / "CLAUDE.md")
    schemes = record.schemes()
    paths = record.paths()
    return [*(s.output for s in schemes if s.output),
            *(f"{s.dir}/README.md" for s in schemes if not s.output),
            *(j.output for j in record.journals()),
            *(c.output for c in record.chains()),
            *(v.output for v in record.views()),
            paths.reports, paths.record, paths.configuration]


def test_every_file_the_index_writes_is_named():
    cfg = config.current()
    named = [cfg.root / p for p in named_paths()]
    missing = [cfg.rel(out) for out in adr_index.outputs(nested=False)
               if not any(out == n or n in out.parents for n in named)]
    assert missing == []


def test_it_names_each_kind_of_output():
    named = named_paths()
    for path in ("docs/decisions", "docs/design-principles.md",
                 "record/passages.d/README.md", "docs/devlog",
                 "docs/reports", "docs/record.md", "docs/configuration.md"):
        assert path in named


def test_claude_md_is_no_view_of_luria():
    """mantle writes it (views.yaml `files.bootloader`); luria claims no output there."""
    assert "bootloader" not in config.current().views
    assert all(v.output != "CLAUDE.md" for v in views._Record(
        config.current().root / "CLAUDE.md").views())


def test_paths_and_scheme_render_kinds_reach_a_template():
    record = views._Record(config.current().root / "CLAUDE.md")
    kinds = {s.prefix: s.render for s in record.schemes()}
    assert kinds == {"ADR": "index", "DP": "document", "SEC": "index"}
    assert record.paths().record == "docs/record.md"
    # Its value pages are views too, one per grouped field (ADR-147).
    assert [v.output for v in record.views()] == [
        "docs/decisions/tags/{term}.md", "docs/decisions/status/{term}.md"]
