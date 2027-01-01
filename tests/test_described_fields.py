# tests/test_described_fields.py
"""A field may be declared only to say what it is for (#319)."""
import pytest

from _config import merged
from luria import config, contract, lint, new, templates

BASE = """
schemes:
  SOTA:
    dir: record/practices.d
    fields:
      consensus_note: %s
"""


@pytest.fixture
def scheme(tmp_path, monkeypatch):
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))

    def load(table: str):
        (tmp_path / "luria.yaml").write_text(merged(BASE % table))
        config.reset()
        return config.current().schemes["SOTA"]
    return load


@pytest.mark.parametrize("table", ["{blurb: Why the reading stands.}",
                                   "{label: Consensus note}"])
def test_a_description_is_a_declaration(scheme, table):
    (field,) = scheme(table).plain_fields
    assert not (field.required or field.many or field.unique)


def test_the_record_says_what_it_is_for(scheme):
    [line] = [ln for ln in contract.describe(contract.for_scheme(
        scheme("{blurb: Why the reading stands.}"))) if "consensus_note" in ln]
    assert "optional" in line and "*Why the reading stands.*" in line


@pytest.mark.parametrize("value", ["", "consensus_note: one line\n",
                                   "consensus_note:\n- a\n- b\n"])
def test_nothing_checks_it(scheme, value, tmp_path):
    s = scheme("{blurb: Why the reading stands.}")
    s.dir.mkdir(parents=True)
    text = f"---\nstatus: Active\ntitle: 'T'\n{value}---\n\n# SOTA-001: T\n"
    (s.dir / "SOTA-001.md").write_text(text)
    (s.dir / "_template.md").write_text(text.replace("001", "NNN"))
    errors: list[str] = []
    lint.check_frontmatter(errors)
    assert [e for e in errors if "consensus_note" in e] == []
    assert [r for r in templates.rows() if "consensus_note" in r] == []


def test_luria_new_takes_it_as_a_flag(scheme):
    assert "consensus_note" in new.declared_fields(
        scheme("{blurb: Why the reading stands.}"))


@pytest.mark.parametrize("table", ["{}", "{many: false}", "{blurb: ''}"])
def test_a_table_that_says_nothing_is_still_refused(scheme, table):
    with pytest.raises(ValueError, match="says nothing"):
        scheme(table)
