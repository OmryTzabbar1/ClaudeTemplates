# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-29-compliance-monitor.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/claude_compliance_monitor.py, driven exactly as Claude Code drives it:
SessionStart records the base commit and shows Claude the last report's failures; Stop
writes the report and tells the user when a check fails; `report` prints it on demand."""
import json
import os
import subprocess

from conftest import hook_output

HOOK = "claude_compliance_monitor.py"
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def repo(project):
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "base"]):
        subprocess.run(["git", *args], cwd=project, check=True, capture_output=True, env=ENV)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=project, capture_output=True,
                          text=True).stdout.strip()


def state(project):
    return json.loads((project / ".claude" / "compliance_session.json").read_text())


def test_session_start_records_the_base_and_compaction_keeps_it(project, run_hook):
    (project / "CONTEXT.md").write_text("")
    head = repo(project)
    run_hook(HOOK, {"hook_event_name": "SessionStart", "source": "startup"}, project, "start")
    assert state(project)["base"] == head
    (project / ".claude" / "compliance_session.json").write_text(json.dumps({"base": "older"}))
    run_hook(HOOK, {"hook_event_name": "SessionStart", "source": "compact"}, project, "start")
    assert state(project)["base"] == "older"


def test_session_start_shows_claude_the_last_reports_failures(project, run_hook):
    (project / ".claude").mkdir()
    (project / ".claude" / "last_compliance_report.json").write_text(json.dumps({
        "timestamp": "t", "summary": {"failed": 1},
        "checks": {"line_count_accuracy": {"status": "FAIL", "details": [{"file": "a.py"}]}}}))
    out = hook_output(run_hook(HOOK, {"hook_event_name": "SessionStart", "source": "startup"}, project, "start"))
    assert out["hookEventName"] == "SessionStart" and "line_count_accuracy" in out["additionalContext"]


def test_stop_writes_the_report_and_tells_the_user_only_on_failure(project, run_hook):
    (project / "CONTEXT.md").write_text("")
    result = run_hook(HOOK, {"hook_event_name": "Stop"}, project, "stop")
    report = json.loads((project / ".claude" / "last_compliance_report.json").read_text())
    assert report["summary"]["failed"] == 0 and result.stdout.strip() == ""
    (project / "src" / "ingest" / "load.py").write_text("x = 1\n")
    result = run_hook(HOOK, {"hook_event_name": "Stop"}, project, "stop")
    assert "file_registration" in json.loads(result.stdout)["systemMessage"]


def test_report_prints_every_check_and_exits_nonzero_on_failure(project, run_hook):
    (project / "CONTEXT.md").write_text("")
    (project / "src" / "ingest" / "load.py").write_text("x = 1\n")
    result = run_hook(HOOK, {}, project, "report")
    assert result.returncode == 1
    assert "✗ FAIL  file_registration" in result.stdout and "— SKIP  version_incremented" in result.stdout
