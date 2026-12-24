# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/claude_subagent_gate.py.

The old hook printed its reminder to stderr with exit 0, which Claude Code
never shows to anyone. The reminder must instead be appended to the subagent's
own prompt via updatedInput, keeping every other tool_input field intact.
"""
from conftest import hook_output

HOOK = "claude_subagent_gate.py"


def agent_event(prompt, subagent_type="general-purpose"):
    return {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": "Agent",
            "tool_input": {"prompt": prompt, "description": "do work",
                           "subagent_type": subagent_type}}


def test_reminder_is_appended_to_subagent_prompt(project, run_hook):
    out = hook_output(run_hook(HOOK, agent_event("Build the parser"), project))
    new = out["updatedInput"]
    assert new["prompt"].startswith("Build the parser")
    assert "MANDATORY SUBAGENT COMPLIANCE" in new["prompt"]
    assert out["permissionDecision"] == "allow"


def test_other_tool_input_fields_survive(project, run_hook):
    new = hook_output(run_hook(HOOK, agent_event("Build it"), project))["updatedInput"]
    assert new["description"] == "do work" and new["subagent_type"] == "general-purpose"


def test_prompt_with_compliance_marker_is_untouched(project, run_hook):
    r = run_hook(HOOK, agent_event("First read CLAUDE.md, then build it"), project)
    assert r.returncode == 0 and hook_output(r) is None


def test_read_only_subagent_types_are_skipped(project, run_hook):
    assert hook_output(run_hook(HOOK, agent_event("find files", "Explore"), project)) is None


def test_tdd_reminder_file_is_included_when_present(project, run_hook):
    (project / "hooks").mkdir()
    (project / "hooks" / "tdd_reminder.txt").write_text("IRON LAW TEXT")
    new = hook_output(run_hook(HOOK, agent_event("Build it"), project))["updatedInput"]
    assert "IRON LAW TEXT" in new["prompt"]


def test_unparseable_event_is_silent(project, run_hook):
    r = run_hook(HOOK, {}, project)
    assert r.returncode == 0 and r.stdout == ""
