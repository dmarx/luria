# tests/test_new_raw_text.py
"""`luria new` files text flags as they were typed (#522).

Fire reads each argument as a Python literal, so `--title 'One, two'`
arrived as a tuple: an ADR crashed and a devlog entry was titled
`('One', 'two')`. These run the command line itself, since the fault is in
how the line is parsed and a direct call to `new.run` never shows it."""
import sys
from pathlib import Path

import pytest
import yaml

from _config import merged
from luria import cli, config, yaml_edit

CONFIG = """
schemes:
  ADR:
    dir: record/decisions.d
    references:
      extends: {scheme: ADR, many: true, required: false}
journals:
  devlog: {dir: record/devlog.d, output: docs/devlog}
"""


@pytest.fixture
def new(tmp_path, monkeypatch, capsys):
    (tmp_path / "luria.yaml").write_text(merged(CONFIG))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()

    def run(*args: str) -> tuple[dict, str]:
        monkeypatch.setattr(sys, "argv", ["luria", "new", *args])
        assert cli.main() == 0
        path = Path(tmp_path, capsys.readouterr().out.strip().splitlines()[-1])
        _, head, body = path.read_text().split("---\n", 2)
        return yaml.safe_load(head), body
    return run


TITLES = ["One, two", "One,two", "2026", "1, 2", "[draft] one", "True",
          "a: b", "it's, \"quoted\"", "('a', 'b')", "{a: 1}", r"a \d \1 path"]


@pytest.mark.parametrize("title", TITLES)
@pytest.mark.parametrize("kind", ["adr", "devlog"])
def test_a_title_is_filed_as_typed(new, kind, title):
    assert new(kind, "--title", title)[0]["title"] == title
    assert new(kind, f"--title={title}")[0]["title"] == title


def test_a_positional_title_is_filed_as_typed(new):
    assert new("adr", "One, two")[0]["title"] == "One, two"


def test_a_summary_and_a_body_are_filed_as_typed(new):
    meta, body = new("adr", "--title", "T", "--summary", "1, 2",
                     "--body", "First,second")
    assert meta["summary"] == "1, 2"
    assert body.rstrip().endswith("First,second")


def test_lists_are_still_lists(new):
    meta, _ = new("adr", "--title", "T", "--tags", "record,mechanism",
                  "--extends", "ADR-001,ADR-002")
    assert str(meta["tags"]).split(", ") == ["record", "mechanism"]
    assert meta["extends"] == ["ADR-001", "ADR-002"]


def test_a_migration_title_is_filed_as_typed(new, tmp_path):
    title = 'Areas, "scenes" and a scheme'
    with pytest.raises(ValueError):
        new("migration", "--title", title)       # a spec has no frontmatter
    spec = next((tmp_path / "record/migrations.d").glob("*"))
    assert yaml.safe_load(spec.read_text())["title"] == title


@pytest.mark.parametrize("value", [*TITLES, "two\nlines", "tab\there", "é — …"])
def test_a_scalar_reads_back_as_written(value):
    assert yaml.safe_load(f"k: {yaml_edit.scalar(value)}") == {"k": value}
