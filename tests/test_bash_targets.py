# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-29-bash-gate-and-dismissals.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/bash_targets.py — which gated files a Bash command may write, and which
docs it reads. Deliberately conservative: a false alarm costs one CONTEXT read."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks"))
from bash_targets import mentioned_paths, read_paths, written_paths  # noqa: E402

DIRS = ["src/ingest/"]


def test_writes_by_shell_and_by_inline_python_are_caught():
    for cmd, target in [("echo x > src/ingest/a.py", "a.py"), ("sed -i '' 's/a/b/' src/ingest/a.py", "a.py"),
                        ("cat > src/ingest/new.py <<'EOF'\nx\nEOF", "new.py"),
                        ("cp /tmp/a.py src/ingest/a.py", "a.py"), ("printf x | tee -a src/ingest/a.py", "a.py"),
                        ("rm src/ingest/a.py", "a.py"),
                        ("python3 - <<'EOF'\np='src/ingest/a.py'; open(p,'w').write(s)\nEOF", "a.py")]:
        assert written_paths(cmd, DIRS, "/repo") == ["src/ingest/" + target], cmd


def test_reads_and_harmless_redirects_are_not_writes():
    for cmd in ["cat src/ingest/a.py", "grep -n x src/ingest/a.py 2>&1 | head",
                "python3 -m pytest tests/ > /dev/null", "wc -l src/ingest/a.py",
                "sed -n 1,20p src/ingest/a.py 2>/dev/null"]:
        assert written_paths(cmd, DIRS, "/repo") == [], cmd


def test_absolute_paths_are_made_relative_and_siblings_ignored():
    assert mentioned_paths("cat /repo/src/ingest/a.py src/ingestion/b.py", DIRS, "/repo") == ["src/ingest/a.py"]
    assert written_paths('cd "/repo" && echo x >> src/ingest/a.py', DIRS, "/repo") == ["src/ingest/a.py"]


def test_a_doc_shown_by_cat_sed_or_head_counts_as_read():
    docs = ["CONTEXT.md", "Docs/CONTEXT_ingest.md"]
    assert read_paths("sed -n 1,80p Docs/CONTEXT_ingest.md; head CONTEXT.md", docs, "/repo") == docs[::-1]
    assert read_paths("grep -c x Docs/CONTEXT_ingest.md", docs, "/repo") == []
    assert read_paths("echo hi > Docs/CONTEXT_ingest.md", docs, "/repo") == []
