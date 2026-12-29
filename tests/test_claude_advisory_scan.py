# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/claude_advisory_scan.py, driven exactly as Claude Code drives it."""
import json

from conftest import file_event, hook_output

HOOK = "claude_advisory_scan.py"


def post(path):
    return file_event("Edit", path, event="PostToolUse")


def test_warning_reaches_claude_as_additional_context(project, run_hook):
    src = project / "src/ingest/a.py"
    src.write_text("x = call(timeout=30)\n")
    out = hook_output(run_hook(HOOK, post(src), project, "scan"))
    assert out["hookEventName"] == "PostToolUse"
    assert "Possible hardcoded timeout" in out["additionalContext"]
    assert "Line 1" in out["additionalContext"]


def test_line_count_warning_near_limit(project, run_hook):
    src = project / "src/ingest/long.py"
    src.write_text("pass\n" * 9)
    out = hook_output(run_hook(HOOK, post(src), project, "scan"))
    assert "LINE COUNT" in out["additionalContext"]


def test_clean_file_prints_nothing(project, run_hook):
    src = project / "src/ingest/ok.py"
    src.write_text("x = 1\n")
    r = run_hook(HOOK, post(src), project, "scan")
    assert r.returncode == 0 and hook_output(r) is None


def test_missing_path_is_silent(project, run_hook):
    r = run_hook(HOOK, {"tool_input": {}}, project, "scan")
    assert r.returncode == 0 and r.stdout == ""


def test_dismiss_writes_log_under_project_root(project, run_hook):
    r = run_hook(HOOK, {}, project, "dismiss", "src/ingest/a.py:1", "timeout",
                 "API documents a 30s server-side cap")
    assert r.returncode == 0
    log = json.loads((project / ".claude/advisory_dismissals.json").read_text())
    assert log[0]["file"] == "src/ingest/a.py" and log[0]["line"] == 1


def test_dismiss_rejects_short_reason(project, run_hook):
    r = run_hook(HOOK, {}, project, "dismiss", "src/ingest/a.py:1", "timeout", "fine")
    assert r.returncode == 1


def test_files_outside_source_dirs_are_not_scanned(project, run_hook):
    """The 150-line cap and hardcoded-value rules apply to source files only,
    exactly as the pre-commit gate scopes them — not to docs like CLAUDE.md."""
    doc = project / "CLAUDE.md"
    doc.write_text("timeout = 30\n" * 20)
    r = run_hook(HOOK, post(doc), project, "scan")
    assert r.returncode == 0 and hook_output(r) is None


def test_excluded_dir_inside_source_dir_is_not_scanned(project, run_hook):
    cache = project / "src" / "ingest" / "__pycache__"
    cache.mkdir()
    (cache / "x.py").write_text("t(timeout=5)\n")
    assert hook_output(run_hook(HOOK, post(cache / "x.py"), project, "scan")) is None


def test_a_dismissal_keeps_the_line_text_and_silences_it_wherever_the_line_moves(project, run_hook):
    src = project / "src/ingest/a.py"
    src.write_text("x = call(timeout=30)\n")
    run_hook(HOOK, {}, project, "dismiss", "src/ingest/a.py:1", "Possible hardcoded timeout",
             "API documents a 30s server-side cap")
    log = json.loads((project / ".claude/advisory_dismissals.json").read_text())
    assert log[0]["text"] == "x = call(timeout=30)"
    src.write_text("import os\n\nx = call(timeout=30)\ny = call(timeout=5)\n")
    message = hook_output(run_hook(HOOK, post(src), project, "scan"))["additionalContext"]
    assert "Line 4" in message and "Line 3" not in message
