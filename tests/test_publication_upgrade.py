# tests/test_publication_upgrade.py
"""`luria upgrade publication`: each key that asked luria for a page becomes
a views.yaml binding, and the record's own words around it stay."""
from __future__ import annotations

from pathlib import Path

import yaml

from luria import publication_upgrade

CONFIG = """\
schemes:
  LINE:
    dir: record/lines.d
    output: docs/lines
    render: index
    # Numbered when filed, so a line keeps its place.
    alias: LINE-{slug}
  DP:
    dir: record/principles.d
    output: docs/design-principles.md
    render: document
"""


def record(tmp_path: Path, config: str = CONFIG, views: str | None = None) -> Path:
    (tmp_path / "luria.yaml").write_text(config, encoding="utf-8")
    if views is not None:
        (tmp_path / "views.yaml").write_text(views, encoding="utf-8")
    return tmp_path


def test_an_index_scheme_is_bound_and_its_keys_go(tmp_path):
    config, views, moved, by_hand = publication_upgrade.plan(record(tmp_path))
    files = yaml.safe_load(views)["files"]
    assert files["line-index"] == {"layout": "scheme-index", "scheme": "LINE",
                                   "output": "docs/lines/README.md"}
    line = yaml.safe_load(config)["schemes"]["LINE"]
    assert "render" not in line and "output" not in line
    assert yaml.safe_load(config)["schemes"]["DP"]["render"] == "document"
    assert [m.where for m in moved] == ["schemes.LINE.render"] and by_hand == []


def test_a_comment_under_a_deleted_key_stays(tmp_path):
    """Written about `alias:`, it sat after `render:`: nucleation's LINE."""
    config, *_ = publication_upgrade.plan(record(tmp_path))
    assert "    # Numbered when filed, so a line keeps its place.\n    alias: LINE-{slug}\n" in config


def test_a_page_already_bound_is_not_bound_twice(tmp_path):
    views = ("files:\n  lines-index:\n    output: docs/lines/README.md\n"
             "    layout: scheme-index\n    scheme: LINE\n")
    _, out, moved, _ = publication_upgrade.plan(record(tmp_path, views=views))
    assert list(yaml.safe_load(out)["files"]) == ["lines-index"]
    assert [m.where for m in moved] == ["schemes.LINE.render"]


def test_a_second_run_changes_nothing(tmp_path, capsys):
    root = record(tmp_path)
    publication_upgrade.run(root)
    first = ((root / "luria.yaml").read_text(), (root / "views.yaml").read_text())
    publication_upgrade.run(root)
    assert ((root / "luria.yaml").read_text(), (root / "views.yaml").read_text()) == first
    assert "nothing to move" in capsys.readouterr().out


def test_paths_reports_goes_and_says_what_replaces_it(tmp_path, capsys):
    """Nothing to bind: the record writes its own composition (the how-to),
    so the key goes and the upgrade says so."""
    root = record(tmp_path, CONFIG + "paths:\n  docs: docs\n  reports: docs/reports\n")
    config, _, _, by_hand = publication_upgrade.plan(root)
    assert yaml.safe_load(config)["paths"] == {"docs": "docs"}
    assert [m.where for m in by_hand] == ["paths.reports"]
    publication_upgrade.run(root)
    assert "reports" not in (root / "luria.yaml").read_text()
    assert "paths.reports" in capsys.readouterr().err


def test_site_goes_and_its_title_names_mantle_s_site(tmp_path, capsys):
    """luria builds no site since 3.0: `site:` goes, its title becomes
    views.yaml's, and the rest (branding, exclusions) is named as left."""
    root = record(tmp_path, CONFIG + "site:\n  title: Widgets\n  social_cards: false\n")
    config, views, _, by_hand = publication_upgrade.plan(root)
    assert "site" not in yaml.safe_load(config)
    assert yaml.safe_load(views)["title"] == "Widgets"
    assert [m.where for m in by_hand] == ["site"]
    publication_upgrade.run(root)
    assert "mantle's site action" in capsys.readouterr().err


def test_a_title_views_yaml_already_has_is_kept(tmp_path):
    root = record(tmp_path, CONFIG + "site:\n  title: Widgets\n", views="title: Gadgets\nfiles: {}\n")
    _, views, _, _ = publication_upgrade.plan(root)
    assert yaml.safe_load(views)["title"] == "Gadgets"
