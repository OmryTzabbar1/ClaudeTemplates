# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-29-compliance-monitor.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/compliance_checks.py — the six checks of agents/compliance_monitor.md,
run deterministically on a throwaway project."""
import json
import os
import subprocess
import sys

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks"))
import compliance_checks as cc  # noqa: E402

CTX = "ContextModuleDocumentation/CONTEXT_ingest.md"


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def config(root):
    return yaml.safe_load((root / "compliance_config.yaml").read_text())


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True,
                   env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                            GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"))


def test_a_source_file_missing_from_either_context_file_fails(project):
    write(project, "src/ingest/load.py", "x = 1\n")
    write(project, "src/ingest/parse.py", "x = 1\n")
    write(project, "CONTEXT.md", "load.py parse.py\n")
    write(project, CTX, "load.py\n")
    out = cc.file_registration(str(project), config(project))
    assert out["status"] == "FAIL"
    assert out["details"] == [{"file": "src/ingest/parse.py", "missing_from": CTX}]


def test_line_counts_must_match_except_in_history_sections(project):
    write(project, "src/ingest/load.py", "a\nb\nc\n")
    write(project, CTX, "├── load.py   (3 lines)\n\n## Recent Changes\n- load.py (1) was tiny\n")
    write(project, "CONTEXT.md", "src/ingest/load.py (2)\n")
    out = cc.line_count_accuracy(str(project), config(project))
    assert out["status"] == "FAIL"
    assert out["details"] == [{"file": "src/ingest/load.py", "documented": 2, "actual": 3,
                               "context_file": "CONTEXT.md"}]


def test_a_test_file_name_is_not_read_as_the_source_file_it_contains(project):
    write(project, "src/ingest/load.py", "a\n")
    write(project, "tests/test_load.py", "a\nb\n")
    write(project, "CONTEXT.md", "test_load.py (2) · load.py (1)\n")
    assert cc.line_count_accuracy(str(project), config(project))["status"] == "PASS"


def test_contract_producer_and_consumer_files_must_exist(project):
    write(project, "src/ingest/load.py", "")
    write(project, "CONTEXT.md", "## Interface Contracts\n\n| Producer | Output | Consumer |\n|---|---|---|\n"
                                 "| `src/ingest/load.py` | `out/<date>.csv` | `src/ingest/gone.py` |\n\n## Next\n")
    out = cc.interface_contracts(str(project), config(project))
    assert out["status"] == "FAIL" and out["details"] == [{"file": "src/ingest/gone.py", "row": 1}]


def test_a_modified_md_must_bump_its_version(project):
    git(project, "init", "-q")
    write(project, "docs/A.md", "Version: 1.0.0\n")
    write(project, "docs/B.md", "Version: 1.0.0\n")
    write(project, "docs/PROGRESS.md", "running state\n")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "base")
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=project, capture_output=True, text=True).stdout.strip()
    write(project, "docs/A.md", "Version: 1.0.0\nchanged\n")
    write(project, "docs/B.md", "Version: 1.1.0\nchanged\n")
    write(project, "docs/C.md", "new, no version\n")
    write(project, "docs/PROGRESS.md", "running state, no version by design\n")
    out = cc.version_incremented(str(project), config(project), base)
    assert out["status"] == "FAIL"
    assert out["details"] == [{"file": "docs/A.md", "old": "1.0.0", "current": "1.0.0"}]


def test_a_path_the_docs_name_must_exist(project):
    write(project, "src/ingest/load.py", "")
    write(project, "CONTEXT.md", "`src/ingest/load.py` `src/ingest/old.py` `out/<date>.csv` `data/x.csv`\n"
                                 "## Session log\n`src/ingest/older.py`\n")
    out = cc.removed_files_cleaned(str(project), config(project))
    assert out["status"] == "FAIL" and out["details"] == [{"file": "src/ingest/old.py", "context_file": "CONTEXT.md"}]


def test_dismissals_need_a_long_enough_reason(project):
    write(project, ".claude/advisory_dismissals.json", json.dumps([
        {"file": "a.py", "line": 1, "reason": "protocol constant, not a tunable"},
        {"file": "b.py", "line": 2, "reason": "ok"}]))
    write(project, "a.py", "x = 1\n")
    out = cc.advisory_dismissals_reviewed(str(project), config(project))
    assert out["status"] == "FAIL"
    assert [(d["file"], d["problem"][:14]) for d in out["details"]] == [
        ("a.py", "no line text r"), ("b.py", "reason shorter")]
    assert cc.advisory_dismissals_reviewed(str(project / "nowhere"), config(project))["status"] == "SKIP"


def test_run_all_writes_every_check_and_a_summary(project):
    write(project, "CONTEXT.md", "")
    report = cc.run_all(str(project), config(project), base=None)
    assert set(report["checks"]) == set(cc.CHECKS)
    assert report["checks"]["version_incremented"]["status"] == "SKIP"
    assert sum(report["summary"].values()) == len(cc.CHECKS)


def test_a_root_file_is_reported_once(project):
    write(project, "setup.sh", "a\nb\n")
    write(project, "CONTEXT.md", "setup.sh (5 lines)\n")
    assert len(cc.line_count_accuracy(str(project), config(project))["details"]) == 1


def test_line_counts_match_wc_l_when_the_last_line_has_no_newline(project):
    write(project, "src/ingest/load.py", "a\nb")
    write(project, "CONTEXT.md", "src/ingest/load.py (1)\n")
    assert cc.line_count_accuracy(str(project), config(project))["status"] == "PASS"


def test_a_line_marked_planned_may_name_a_file_not_yet_written(project):
    write(project, "CONTEXT.md", "| `src/ingest/later.py` | planned |\n| `src/ingest/gone.py` | built |\n")
    out = cc.removed_files_cleaned(str(project), config(project))
    assert [d["file"] for d in out["details"]] == ["src/ingest/gone.py"]


def test_padded_counts_are_read(project):
    write(project, "src/ingest/load.py", "a\n")
    write(project, CTX, "├── load.py   (  9 lines)  — loader\n")
    assert cc.line_count_accuracy(str(project), config(project))["details"][0]["documented"] == 9


def test_a_dismissal_whose_line_is_gone_is_stale(project):
    write(project, "src/ingest/load.py", "OK = 200\n")
    write(project, ".claude/advisory_dismissals.json", json.dumps([
        {"file": "src/ingest/load.py", "line": 9, "text": "OK = 200", "reason": "protocol constant, not tunable"},
        {"file": "src/ingest/load.py", "line": 2, "text": "LIMIT = 5", "reason": "moved to config since then"},
        {"file": "src/ingest/gone.py", "line": 1, "text": "A = 1", "reason": "file was deleted later on"}]))
    out = cc.advisory_dismissals_reviewed(str(project), config(project))
    assert out["status"] == "FAIL"
    assert [(d["file"], d["problem"]) for d in out["details"]] == [
        ("src/ingest/load.py", "line no longer in the file"), ("src/ingest/gone.py", "line no longer in the file")]
