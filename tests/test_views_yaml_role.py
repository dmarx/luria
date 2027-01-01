# tests/test_views_yaml_role.py
"""`views.yaml` is in a role from the start (#510).

Its blurbs and comments cite the record. A file no role names is one no
text check reads and `luria concretize` does not renumber, so a temporary
code cited there dangled once the document it named took its number. The
scaffold, and the upgrade that writes roles, name the file."""
import yaml

from luria import bundles_upgrade, concretize, config, init, lint


def _use(root, monkeypatch):
    monkeypatch.setenv("LURIA_ROOT", str(root))
    config.reset()


def _cite(root, code: str) -> None:
    views = root / "views.yaml"
    views.write_text(views.read_text() + f"# The index is {code}'s.\n")


def test_a_fresh_record_checks_views_yaml(tmp_path, monkeypatch, capsys):
    init.run(into=str(tmp_path))
    _use(tmp_path, monkeypatch)
    _cite(tmp_path, "ADR-777")      # unresolved-ok: ADR-777 — the finding
    capsys.readouterr()
    lint.run()                      # an unresolved code warns by default
    said = capsys.readouterr()
    found = (said.out + said.err).partition("ADR-777 resolves to no document")[2]
    assert found.splitlines()[1].strip().startswith("views.yaml:")


def test_a_fresh_record_renumbers_views_yaml(tmp_path, monkeypatch):
    init.run(into=str(tmp_path))
    _use(tmp_path, monkeypatch)
    assert tmp_path / "views.yaml" in concretize.rewritable_files()


def _old_record(root, monkeypatch, text: str) -> dict:
    (root / "luria.yaml").write_text(text)
    (root / "README.md").write_text("# Readme\n")
    _use(root, monkeypatch)
    bundles_upgrade.run(root)
    return yaml.safe_load((root / "luria.yaml").read_text())["roles"]


def test_the_upgrade_names_views_yaml(tmp_path, monkeypatch):
    (tmp_path / "views.yaml").write_text("files: {}\n")
    roles = _old_record(tmp_path, monkeypatch, "issue_url: ''\n")
    assert roles["code"] == {"paths": ["views.yaml"], "checks": "code"}


def test_the_upgrade_adds_it_after_the_globs_once(tmp_path, monkeypatch):
    (tmp_path / "views.yaml").write_text("files: {}\n")
    old = "code:\n  globs:\n  - src/*.py\n  # why tools\n  - tools/*.py\n"
    roles = _old_record(tmp_path, monkeypatch, old)
    assert roles["code"]["paths"] == ["src/*.py", "tools/*.py", "views.yaml"]
    assert "# why tools" in (tmp_path / "luria.yaml").read_text()


def test_the_upgrade_does_not_repeat_it(tmp_path, monkeypatch):
    (tmp_path / "views.yaml").write_text("files: {}\n")
    roles = _old_record(tmp_path, monkeypatch, "code:\n  globs:\n  - '*.yaml'\n")
    assert roles["code"]["paths"] == ["*.yaml"]


def test_the_upgrade_leaves_it_out_where_there_is_none(tmp_path, monkeypatch):
    assert "code" not in _old_record(tmp_path, monkeypatch, "issue_url: ''\n")
