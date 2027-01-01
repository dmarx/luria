# tests/test_yaml_edit.py
"""Editing a config without destroying it.

Three commands rewrite a file a person wrote. Both obvious ways of doing that
are wrong in a way nothing reports: `OmegaConf.merge` composes correctly and
drops every comment, and line surgery keeps the comments and puts the block in
the wrong mapping — because YAML nests by indentation, so an indented block
appended to a document joins whichever top-level key happens to be last.

These are tests for the failure modes, not for the API: each one is a shape
the old line-editing produced and a parser cannot.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from luria import yaml_edit

CONFIG = """\
# what this record is
vocabularies:
  statuses:
    Active:
      blurb: in force   # the one that must exist
schemes:
  # ADR — decisions.
  ADR:
    dir: record/decisions.d
remotes:
  ADR:
    url: https://example.test/adr
journals:
  devlog:
    dir: record/devlog.d
"""


def _loaded(text: str) -> dict:
    return yaml.safe_load(text)


def test_a_block_lands_in_the_mapping_it_was_addressed_to():
    # The bug: appended after `journals:`, an indented RFC block becomes a
    # journal, and every reader agrees it is one.
    data = yaml_edit.load(CONFIG)
    yaml_edit.set_block(yaml_edit.ensure(data, ("schemes",)), "RFC",
                        {"dir": "record/rfcs.d"})
    out = _loaded(yaml_edit.dump(data))
    assert "RFC" in out["schemes"]
    assert "RFC" not in out["journals"]


def test_an_edit_keeps_the_comments_the_file_came_with():
    data = yaml_edit.load(CONFIG)
    yaml_edit.merge_into(data, {"output": "docs/decisions"}, ("schemes", "ADR"))
    out = yaml_edit.dump(data)
    assert "# what this record is" in out
    assert "# ADR — decisions." in out
    assert "# the one that must exist" in out


def test_a_new_block_carries_its_own_comment_above_it():
    data = yaml_edit.load(CONFIG)
    yaml_edit.set_block(yaml_edit.ensure(data, ("schemes",)), "RFC",
                        {"dir": "record/rfcs.d"}, before="RFC — proposals.")
    out = yaml_edit.dump(data)
    assert "  # RFC — proposals.\n  RFC:\n" in out


def test_merging_a_family_keeps_the_families_already_there():
    # Assignment rather than a deep merge would drop ADR, silently and whole.
    data = yaml_edit.load(CONFIG)
    yaml_edit.merge_into(data, {"schemes": {"RFC": {"dir": "record/rfcs.d"}}})
    out = _loaded(yaml_edit.dump(data))
    assert set(out["schemes"]) == {"ADR", "RFC"}


def test_a_rename_reaches_only_the_mapping_it_names():
    # `ADR` is a scheme and a remote here. A text sweep cannot tell them
    # apart; that is the whole reason this goes through a parser.
    data = yaml_edit.load(CONFIG)
    assert yaml_edit.rename_key(data, ("schemes",), "ADR", "DEC")
    out = _loaded(yaml_edit.dump(data))
    assert set(out["schemes"]) == {"DEC"}
    assert set(out["remotes"]) == {"ADR"}


def test_a_renamed_key_stays_where_its_author_put_it():
    data = yaml_edit.load(CONFIG)
    yaml_edit.rename_key(data, ("schemes",), "ADR", "DEC")
    out = yaml_edit.dump(data)
    assert "  # ADR — decisions.\n  DEC:\n" in out
    assert out.index("vocabularies:") < out.index("schemes:") < out.index("remotes:")


def test_renaming_what_is_not_there_changes_nothing():
    data = yaml_edit.load(CONFIG)
    assert not yaml_edit.rename_key(data, ("schemes",), "RFC", "DEC")
    assert not yaml_edit.rename_key(data, ("nowhere",), "ADR", "DEC")
    # Refuses to collide rather than overwriting the key it would land on.
    assert not yaml_edit.rename_key(data, ("schemes",), "ADR", "ADR")


def test_at_reports_absence_rather_than_inventing_it():
    data = yaml_edit.load(CONFIG)
    assert yaml_edit.at(data, ("schemes", "ADR"))["dir"] == "record/decisions.d"
    assert yaml_edit.at(data, ("schemes", "RFC")) is None
    assert "RFC" not in _loaded(yaml_edit.dump(data))["schemes"]


def test_span_is_the_lines_the_block_occupies():
    data = yaml_edit.load(CONFIG)
    lines = CONFIG.splitlines()
    start, stop = yaml_edit.span(data, ("schemes", "ADR"))
    assert lines[start].strip() == "ADR:"
    assert lines[stop].strip() == "remotes:"
    # The last entry in the document runs to the end.
    assert yaml_edit.span(data, ("journals", "devlog"))[1] is None
    assert yaml_edit.span(data, ("schemes", "RFC")) is None


def test_a_regex_survives_the_round_trip():
    # The `uid` patterns are the thing a re-encode breaks, and the reason
    # every emitter in this project is a writer that knows its own rules.
    text = 'remotes:\n  ARXIV:\n    uid: (\\d{4})[.:](\\d{4,5})\n'
    out = _loaded(yaml_edit.dump(yaml_edit.load(text)))
    assert out["remotes"]["ARXIV"]["uid"] == "(\\d{4})[.:](\\d{4,5})"


def test_the_shipped_template_is_already_in_the_shape_this_emits():
    # Otherwise the first one-key edit to any config reflows the whole file,
    # and a one-line change reads as a rewrite.
    text = (Path(__file__).resolve().parents[1] / "template"
            / "luria.yaml").read_text(encoding="utf-8")
    assert yaml_edit.dump(yaml_edit.load(text)) == text


def test_deleting_a_key_keeps_the_comment_written_under_it():
    """A comment line after a key's value is held on that key: deleting
    the key must not take the comment with it, since it was written about
    what follows (nucleation's `# Numbered when filed`, under `render:`)."""
    doc = yaml_edit.load("a:\n  dir: x\n  render: index\n"
                         "  # About alias, not render.\n  alias: y\n")
    yaml_edit.delete(doc["a"], "render")
    assert yaml_edit.dump(doc) == ("a:\n  dir: x\n"
                                   "  # About alias, not render.\n  alias: y\n")


def test_deleting_the_first_key_keeps_the_comment_under_it():
    doc = yaml_edit.load("a:\n  render: index\n  # About dir.\n  dir: x\n")
    yaml_edit.delete(doc["a"], "render")
    assert "# About dir." in yaml_edit.dump(doc) and "render" not in yaml_edit.dump(doc)


def test_deleting_a_key_after_a_nested_mapping_keeps_its_comment():
    doc = yaml_edit.load("a:\n  fields:\n    f: 1\n  render: index\n"
                         "  # About alias.\n  alias: y\n")
    yaml_edit.delete(doc["a"], "render")
    out = yaml_edit.dump(doc)
    assert "# About alias." in out and "render" not in out
    assert yaml_edit.load(out) == {"a": {"fields": {"f": 1}, "alias": "y"}}


# ── The file keeps its own indentation (#523) ─────────────────────────────

STYLES = {
    "flush lists": "a:\n- x\n- y\nb:\n  c: 1\n  d:\n  - z\n",
    "indented lists": "a:\n  - x\n  - y\nb:\n  c: 1\n  d:\n    - z\n",
    "four spaces": "a:\n    - x\n    - y\nb:\n    c: 1\n    d:\n        - z\n",
    "four spaces, flush lists": "a:\n- x\nb:\n    c: 1\n    d:\n    - z\n",
    "mappings in a list": "a:\n  - b: 1\n    c: 2\n  - b: 3\n    c: 4\n",
    "a wide dash": "a:\n-   x\n-   y\n",
    "a flow list and a comment": "# top\na: [x, y]\nb:\n    c: 1  # why\n",
}


@pytest.mark.parametrize("text", STYLES.values(), ids=STYLES)
def test_a_document_written_in_one_style_round_trips(text):
    assert yaml_edit.dump(yaml_edit.load(text)) == text


@pytest.mark.parametrize("style", ["indented lists", "four spaces"])
def test_an_edit_touches_only_its_own_line(style):
    text = STYLES[style]
    data = yaml_edit.load(text)
    yaml_edit.delete(data["b"], "c")
    assert yaml_edit.dump(data) == "".join(
        line for line in text.splitlines(keepends=True) if "c: 1" not in line)


def test_a_new_entry_is_written_in_the_file_s_style():
    data = yaml_edit.load(STYLES["four spaces"])
    yaml_edit.merge_into(data, {"e": {"f": ["g"]}})
    assert yaml_edit.dump(data).endswith("e:\n    f:\n        - g\n")


def test_a_mixed_file_takes_the_style_it_uses_most():
    text = "a:\n    b: 1\nc:\n    d: 1\ne:\n  f: 1\n"
    assert yaml_edit.dump(yaml_edit.load(text)) == text.replace("  f", "    f").replace("      f", "    f")


def test_an_empty_document_still_loads_and_dumps():
    assert yaml_edit.dump(yaml_edit.load("")) == "{}\n"
