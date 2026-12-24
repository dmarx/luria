"""A frontmatter field backed by a scheme-local controlled vocabulary.

The third instance of a shape the scheme directory already had twice:
`statuses.yaml` behind `status:`, `tags.yaml` behind `tags:`. A downstream
world-building record carries `worlds: [A, C]` on 37 of 75 entries from a
closed six-value set, absent meaning B, with a page per world wanted — not a
reference, not a tag, not a status. Declared explicitly, closed, with a
default that is an effective value and never a rewrite.
"""

from __future__ import annotations

import yaml

from _config import merged

from pathlib import Path

import pytest

from luria import adr_index, config, contract, doc_refs, lint, ref_status, site, site_page, view_checks
from luria.config import current


WORLDS = """\
A:
  label: The unbroken line
  blurb: the trajectory where the treaty holds
B:
  label: The default
  blurb: where most scenes sit
C:
  label: The long winter
"""


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def scene(root: Path, n: int, extra: str = "") -> Path:
    front = ["---", "status: Active", f"title: 'Scene {n}'", "tags:", "- record",
             "date: '2026-01-01'"]
    if extra:
        front.append(extra)
    front += ["---", "", f"# SCENE-{n:03d}: Scene {n}", "", "Body."]
    return write(root, f"record/scenes.d/SCENE-{n:03d}.md", "\n".join(front) + "\n")


def world(tmp_path, monkeypatch, table: dict | None = None,
          vocab: str | None = WORLDS, name: str = "worlds",
          field: str | None = None, extra: dict | None = None) -> Path:
    field = field or name
    table = {"many": True, "default": ["B"]} if table is None else table
    fields: dict = {field: {"vocabulary": name, **table}}
    # `tags` is a declared field since ADR-098, so a scheme that wants
    # a tag axis says so — which these tests need, since they assert the
    # vocabulary's pages render *beside* the tag pages.
    fields.setdefault("tags", {"many": True, "closed": False})
    cfg: dict = {"issue_url": "https://example.test/issues/{n}",
                 "schemes": {"SCENE": {"dir": "record/scenes.d",
                                       "axis": "tags",
                                       "fields": fields}}}
    # The values live in the config now, under the name the field asks for.
    if vocab is not None:
        cfg["vocabularies"] = {name: yaml.safe_load(vocab)}
    write(tmp_path, "luria.yaml", merged(cfg, extra or {}))
    write(tmp_path, "docs/README.md", "# Docs\n\n- [Scenes](scenes/README.md)\n"
                                      "- [The record](record.md)\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def field():
    """The vocabulary field under test — not the tag axis beside it."""
    f, = [f for f in contract.for_scheme(current().schemes["SCENE"]).fields
          if f.name != "tags"]
    return f


# --- declaration ----------------------------------------------------------

def test_a_declared_vocabulary_is_read_with_its_values(tmp_path, monkeypatch):
    world(tmp_path, monkeypatch)
    v, = current().schemes["SCENE"].vocabularies
    assert (v.field, v.name, v.many, v.required, v.default) == \
        ("worlds", "worlds", True, False, ("B",))
    assert v.name == "worlds" and set(v.values_by_name) == {"A", "B", "C"}
    f = field()
    assert f.vocabulary == "worlds" and f.values == ("A", "B", "C")
    assert f.many and not f.required and f.default == ("B",)


def test_the_defaults_are_one_optional_value_and_no_default(tmp_path, monkeypatch):
    world(tmp_path, monkeypatch, table={})
    v, = current().schemes["SCENE"].vocabularies
    assert (v.many, v.required, v.default) == (False, False, None)


def test_a_vocabulary_with_no_file_is_a_config_error(tmp_path, monkeypatch):
    """Eager, like a tag group that constrains nothing: a declared axis with
    no values would surface as 'no violations', which is the quiet failure."""
    world(tmp_path, monkeypatch, vocab=None)
    with pytest.raises(ValueError, match="no vocabulary named"):
        current()


def test_a_default_outside_the_vocabulary_is_a_config_error(tmp_path, monkeypatch):
    world(tmp_path, monkeypatch, table={"many": True, "default": ["Z"]})
    with pytest.raises(ValueError, match="not in"):
        current()


def test_a_default_takes_the_fields_shape(tmp_path, monkeypatch):
    world(tmp_path, monkeypatch, table={"default": ["B"]})
    with pytest.raises(ValueError, match="one value"):
        current()
    config.reset()
    world(tmp_path, monkeypatch, table={"many": True, "default": "B"})
    with pytest.raises(ValueError, match="a list"):
        current()


def test_required_and_default_together_is_a_config_error(tmp_path, monkeypatch):
    """A field with a default is never absent, so `required` says nothing —
    and a key that says nothing reads as though it did."""
    world(tmp_path, monkeypatch, table={"required": True, "default": "B"})
    with pytest.raises(ValueError, match="never absent"):
        current()


def test_the_axis_is_a_declared_field_like_any_other(tmp_path, monkeypatch):
    """`tags` used to be refused here — it was an axis the code assumed, and
    the mechanism carved it out (ADR-054's deferred `closed` flag was the
    reason). It is a field now: backed by a vocabulary, OPEN, and named by
    the scheme as its axis (ADR-098)."""
    world(tmp_path, monkeypatch, name="tags",
          vocab="a:\n  label: A\n", table={"many": True, "closed": False})
    scheme = current().schemes["SCENE"]
    assert scheme.axis == "tags"
    assert scheme.tags_vocab == "tags"
    assert set(scheme.tags) == {"a"}


def test_a_field_entry_declares_its_type(tmp_path, monkeypatch):
    """`fields` is the table a field's shape and type live in; `vocabulary`
    is the one type it takes today, and an entry naming none is an error
    rather than a field that constrains nothing."""
    write(tmp_path, "luria.yaml", """
luria:
  issue_url: https://example.test/issues/{n}
  schemes:
    SCENE:
      dir: record/scenes.d
      fields:
        worlds:
          default: [B]
""")
    write(tmp_path, "record/scenes.d/worlds.yaml", WORLDS)
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    with pytest.raises(ValueError, match="declares no type"):
        current()


def test_a_field_has_one_declaration(tmp_path, monkeypatch):
    world(tmp_path, monkeypatch, extra="""
                                       schemes:
                                         SCENE:
                                           references:
                                             worlds:
                                               scheme: SCENE
                                       """)
    with pytest.raises(ValueError, match="one declaration"):
        current()


# --- the contract ---------------------------------------------------------

def test_describe_names_the_values_the_default_and_both_files(tmp_path, monkeypatch):
    world(tmp_path, monkeypatch)
    line = next(l for l in contract.describe(
        contract.for_scheme(current().schemes["SCENE"]))
        if not l.startswith("`tags`"))
    assert "`worlds`" in line and "one or more of `A`, `B`, `C`" in line
    assert "absent means `B`" in line
    assert "schemes.SCENE.fields.worlds" in line
    assert "vocabulary 'worlds'" in line


def findings() -> list[str]:
    errors: list[str] = []
    lint.check_contracts(errors)
    return errors


def test_a_value_outside_the_vocabulary_is_a_finding(tmp_path, monkeypatch):
    root = world(tmp_path, monkeypatch)
    scene(root, 1, "worlds:\n- A\n- Z")
    e, = findings()
    assert "`worlds: Z` is not in the `worlds` vocabulary" in e
    assert "vocabulary 'worlds'" in e


def test_a_list_where_one_value_was_declared_is_a_finding(tmp_path, monkeypatch):
    root = world(tmp_path, monkeypatch, table={})
    scene(root, 1, "worlds:\n- A\n- B")
    e, = findings()
    assert "holds 2 values" in e and "one `worlds` value" in e


def test_an_absent_field_with_a_default_is_not_a_finding(tmp_path, monkeypatch):
    root = world(tmp_path, monkeypatch)
    scene(root, 1)
    assert findings() == []


def test_a_required_vocabulary_field_may_not_be_absent(tmp_path, monkeypatch):
    root = world(tmp_path, monkeypatch, table={"many": True, "required": True})
    scene(root, 1)
    e, = findings()
    assert "no `worlds:`" in e and "schemes.SCENE.fields.worlds" in e


def test_effective_values_apply_the_default_without_touching_the_source(tmp_path, monkeypatch):
    root = world(tmp_path, monkeypatch)
    path = scene(root, 1)
    f = field()
    assert contract.effective_values(f, None) == ["B"]
    assert contract.effective_values(f, ["A", "C"]) == ["A", "C"]
    assert "worlds" not in path.read_text()


# --- a page per value ------------------------------------------------------

def rendered(root: Path) -> dict[Path, str]:
    return adr_index.outputs()


def test_indexing_twice_leaves_the_reports_unchanged(tmp_path, monkeypatch):
    """The convergence this bug actually broke, asserted end to end.

    A `Superseded` scene is still a member of its world, so the world page
    cites a retired document. While that page was scannable the reference
    report gained a finding on the second run that the first had not seen —
    `luria index` was not idempotent, and idempotence is the whole basis of
    the staleness check.

    The positive control is the first assertion: a run that renders no report
    would satisfy "unchanged" trivially."""
    root = world(tmp_path, monkeypatch)
    scene(root, 1, "worlds:\n- A")
    write(root, "record/scenes.d/SCENE-002.md", "\n".join([
        "---", "status: Superseded by SCENE-001", "title: 'Scene 2'",
        "tags:", "- record", "date: '2026-01-01'", "worlds:", "- A", "---", "",
        "# SCENE-002: Scene 2", "", "Body citing SCENE-001.",
    ]) + "\n")
    adr_index.run()

    report = root / "docs/reports/reference-status.md"
    assert report.exists(), "no reference report rendered; 'unchanged' would be vacuous"
    before = report.read_text()

    adr_index.run()
    assert report.read_text() == before, (
        "a second `luria index` changed the reference report, so the views are "
        "not a pure function of the sources and staleness cannot be detected"
    )


# --- rendered on the site ----------------------------------------------

def test_the_site_properties_show_the_written_values_not_the_default(tmp_path, monkeypatch):
    root = world(tmp_path, monkeypatch)
    write(root, "views.yaml", "files:\n  worlds:\n    layout: value-page\n"
          "    each: SCENE.worlds\n    output: docs/scenes/worlds/{term}.md\n")
    config.reset()
    path = scene(root, 1, "worlds:\n- A\n- C")
    props, _ = site_page.properties({"status": "Active", "worlds": ["A", "C"]},
                                    path)
    assert props["Worlds"] == ["[[docs/scenes/worlds/A|A]]",
                               "[[docs/scenes/worlds/C|C]]"]
    quiet, _ = site_page.properties({"status": "Active"}, scene(root, 2))
    assert "Worlds" not in quiet


def test_a_status_backed_by_a_vocabulary_is_named_once(tmp_path, monkeypatch):
    """`status:` became an ordinary declared vocabulary (#181), and the
    record line renders it twice for it: once through `statuses.display`,
    which is the only path that can say `Superseded — by X`, and again
    through the generic vocabulary loop that now sees it like any other.
    One field, one bit."""
    write(tmp_path, "luria.yaml", """
luria:
  issue_url: https://example.test/issues/{n}
  schemes:
    ADR:
      dir: record/decisions.d
      fields:
        status:
          vocabulary: adr-statuses
  vocabularies:
    adr-statuses:
      Active:
        label: In force
      Superseded:
        label: Replaced
""")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    where = current().schemes["ADR"].dir / "ADR-001.md"
    props, _ = site_page.properties({"status": "Active"}, where)
    assert list(props) == ["Status"]


def test_a_superseded_status_still_reads_its_successor(tmp_path, monkeypatch):
    """The reason the dedicated path wins over the generic one: the generic
    loop renders the bare word, and only `statuses.display` composes the
    successor the status note carries."""
    write(tmp_path, "luria.yaml", """
luria:
  issue_url: https://example.test/issues/{n}
  schemes:
    ADR:
      dir: record/decisions.d
      fields:
        status:
          vocabulary: adr-statuses
      successor: superseded_by
      references:
        superseded_by:
          scheme: ADR
          many: true
          required: false
  vocabularies:
    adr-statuses:
      Active:
        label: In force
      Superseded:
        label: Replaced
""")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    where = current().schemes["ADR"].dir / "ADR-001.md"
    props, _ = site_page.properties(
        {"status": "Superseded", "superseded_by": ["ADR-002"]}, where)
    assert list(props) == ["Status"]
    line = props["Status"]
    # The successor survives; how its code is spelled is the resolver's,
    # and this fixture has no ADR-002 file for it to point at.
    assert "Superseded — by" in line and "ADR-002" in line
