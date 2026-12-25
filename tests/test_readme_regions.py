# tests/test_readme_regions.py
"""luria filled README regions until 3.0 (badges, citation, site) and fills
none now: the README is a page mantle writes. A region still marked is named
on every `luria index`, and its text left as it stands (DP-1)."""

from luria import adr_index


def test_a_marked_region_is_named_and_left_alone(project, capsys):
    text = ("# P\n\n<!-- luria:badges -->\nold badge\n<!-- /luria:badges -->\n\n"
            "<!-- luria:citation -->\n```bibtex\n```\n<!-- /luria:citation -->\n")
    (project / "README.md").write_text(text, encoding="utf-8")
    adr_index.run()
    out = capsys.readouterr().out
    assert "no `luria:badges` region since 3.0" in out
    assert "no `luria:citation` region since 3.0" in out
    assert (project / "README.md").read_text(encoding="utf-8") == text


def test_a_readme_without_regions_draws_no_notice(project, capsys):
    (project / "README.md").write_text("# P\n", encoding="utf-8")
    adr_index.run()
    assert "region since 3.0" not in capsys.readouterr().out
