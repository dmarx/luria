# tests/test_fact_cache.py
"""The per-file fact cache (ADR-tmp5xf5t).

A fact is the result of a pure function of one file's path and text under one
configuration. The cache keeps it on disk, keyed by the file's content, so a
later run reuses it until the file, the config or luria itself changes.
"""
import sys
import threading
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from luria import config, fact_cache  # noqa: E402


@pytest.fixture
def root(tmp_path, monkeypatch):
    (tmp_path / "luria.yaml").write_text("issue_url: https://example.test/{n}\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    monkeypatch.delenv("LURIA_NO_CACHE", raising=False)
    config.reset()
    fact_cache.forget()
    yield tmp_path
    fact_cache.forget()


def counter():
    calls = []

    def compute(text):
        calls.append(text)
        return {"length": len(text)}
    return calls, compute


def test_a_second_ask_for_the_same_text_does_not_recompute(root):
    calls, compute = counter()
    path = root / "a.md"
    assert fact_cache.memo("k", path, "abc", compute) == {"length": 3}
    assert fact_cache.memo("k", path, "abc", compute) == {"length": 3}
    assert calls == ["abc"]


def test_a_changed_text_is_recomputed(root):
    calls, compute = counter()
    path = root / "a.md"
    fact_cache.memo("k", path, "abc", compute)
    assert fact_cache.memo("k", path, "abcd", compute) == {"length": 4}
    assert calls == ["abc", "abcd"]


def test_kinds_and_paths_are_kept_apart(root):
    calls, compute = counter()
    fact_cache.memo("k", root / "a.md", "abc", compute)
    fact_cache.memo("j", root / "a.md", "abc", compute)
    fact_cache.memo("k", root / "b.md", "abc", compute)
    assert len(calls) == 3


def test_facts_survive_the_process(root):
    """What a later run sees: the in-memory layer is gone, the disk is not."""
    calls, compute = counter()
    path = root / "a.md"
    fact_cache.memo("k", path, "abc", compute)
    fact_cache.flush()
    fact_cache.forget()
    assert fact_cache.memo("k", path, "abc", compute) == {"length": 3}
    assert calls == ["abc"]
    assert (root / ".luria" / "cache").is_dir()


def test_a_config_change_invalidates_every_fact(root):
    calls, compute = counter()
    path = root / "a.md"
    fact_cache.memo("k", path, "abc", compute)
    fact_cache.flush()
    fact_cache.forget()
    (root / "luria.yaml").write_text("issue_url: https://other.test/{n}\n")
    config.reset()
    fact_cache.memo("k", path, "abc", compute)
    assert calls == ["abc", "abc"]


def test_a_stand_in_config_is_its_own_namespace(root):
    """A migration reads the record through a config not yet on disk."""
    calls, compute = counter()
    path = root / "a.md"
    fact_cache.memo("k", path, "abc", compute)
    with config.rooted(root, "issue_url: https://stand-in.test/{n}\n"):
        fact_cache.memo("k", path, "abc", compute)
    assert len(calls) == 2


def test_switched_off_it_computes_every_time_and_writes_nothing(root, monkeypatch):
    monkeypatch.setenv("LURIA_NO_CACHE", "1")
    calls, compute = counter()
    path = root / "a.md"
    fact_cache.memo("k", path, "abc", compute)
    fact_cache.memo("k", path, "abc", compute)
    fact_cache.flush()
    assert len(calls) == 2
    assert not (root / ".luria").exists()


def test_an_unwritable_cache_still_answers(root, capsys):
    (root / ".luria").write_text("a file where the directory would go")
    calls, compute = counter()
    assert fact_cache.memo("k", root / "a.md", "abc", compute) == {"length": 3}
    fact_cache.flush()
    assert calls == ["abc"]
    # Said once, not silently swallowed (DP-001).
    assert "cache" in capsys.readouterr().err


def test_concurrent_asks_agree(root):
    calls, compute = counter()
    out = []

    def ask(i):
        out.append(fact_cache.memo("k", root / f"{i % 7}.md", str(i % 7), compute))

    threads = [threading.Thread(target=ask, args=(i,)) for i in range(70)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    fact_cache.flush()
    assert len(out) == 70
    assert {o["length"] for o in out} == {1}


def test_only_markdown_is_cached(root):
    """A code file's directives can depend on an installed grammar, and on
    whether the grammar could be fetched (luria.syntax): not a fact of the
    file alone. Markdown never consults one."""
    calls, compute = counter()
    fact_cache.memo("k", root / "a.py", "abc", compute)
    fact_cache.memo("k", root / "a.py", "abc", compute)
    assert len(calls) == 2


def test_the_cache_ignores_itself(root):
    """CI runs `git add -A` after a repair. A record whose .gitignore does not
    name the cache would otherwise commit it, so the directory says so
    itself, as `.pytest_cache` does."""
    import subprocess
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    calls, compute = counter()
    fact_cache.memo("k", root / "a.md", "abc", compute)
    fact_cache.flush()
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"],
                            cwd=root, capture_output=True, text=True, check=True)
    assert ".luria" not in status.stdout
