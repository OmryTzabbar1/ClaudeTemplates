# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/claude_read_gate.py, driven exactly as Claude Code drives it."""
import json

from conftest import file_event, hook_output

HOOK = "claude_read_gate.py"
CTX = "ContextModuleDocumentation/CONTEXT_ingest.md"


def test_edit_in_mapped_module_is_denied_before_context_read(project, run_hook):
    r = run_hook(HOOK, file_event("Edit", project / "src/ingest/a.py"), project, "check")
    out = hook_output(r)
    assert r.returncode == 0
    assert out["permissionDecision"] == "deny"
    assert "CONTEXT_ingest.md" in out["permissionDecisionReason"]


def test_read_of_absolute_context_path_unlocks_edit(project, run_hook):
    run_hook(HOOK, file_event("Read", project / CTX, event="PostToolUse"), project, "record")
    r = run_hook(HOOK, file_event("Edit", project / "src/ingest/a.py"), project, "check")
    assert hook_output(r) is None


def test_record_stores_project_relative_path(project, run_hook):
    run_hook(HOOK, file_event("Read", project / CTX, event="PostToolUse"), project, "record")
    state = json.loads((project / ".claude/session_reads.json").read_text())
    assert list(state["reads"]) == [CTX]


def test_record_ignores_event_without_path(project, run_hook):
    run_hook(HOOK, {"session_id": "s1", "tool_input": {}}, project, "record")
    assert not (project / ".claude/session_reads.json").exists()


def test_read_in_another_session_does_not_unlock(project, run_hook):
    run_hook(HOOK, file_event("Read", project / CTX, session="old", event="PostToolUse"), project, "record")
    r = run_hook(HOOK, file_event("Edit", project / "src/ingest/a.py", session="new"), project, "check")
    assert hook_output(r)["permissionDecision"] == "deny"


def test_unmapped_file_is_allowed(project, run_hook):
    r = run_hook(HOOK, file_event("Write", project / "README.md"), project, "check")
    assert r.returncode == 0 and hook_output(r) is None


def test_sibling_dir_with_shared_prefix_is_not_gated(project, run_hook):
    r = run_hook(HOOK, file_event("Edit", project / "src/ingestion/a.py"), project, "check")
    assert hook_output(r) is None


def test_explicit_path_argument_still_supported(project, run_hook):
    r = run_hook(HOOK, {}, project, "check", "src/ingest/a.py")
    assert hook_output(r)["permissionDecision"] == "deny"


def bash(command, session="s1", event="PreToolUse"):
    return {"session_id": session, "hook_event_name": event, "tool_name": "Bash",
            "tool_input": {"command": command}}


def test_bash_write_into_a_module_is_denied_until_its_context_is_read(project, run_hook):
    write = bash("sed -i '' 's/a/b/' src/ingest/a.py")
    assert hook_output(run_hook(HOOK, write, project, "check-bash"))["permissionDecision"] == "deny"
    run_hook(HOOK, bash(f"sed -n 1,40p {CTX}", event="PostToolUse"), project, "record-bash")
    assert hook_output(run_hook(HOOK, write, project, "check-bash")) is None


def test_bash_that_only_reads_a_module_is_allowed(project, run_hook):
    assert hook_output(run_hook(HOOK, bash("cat src/ingest/a.py"), project, "check-bash")) is None
