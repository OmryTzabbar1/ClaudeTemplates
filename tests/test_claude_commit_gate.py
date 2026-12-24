# Area: Hooks
# PRD: docs/superpowers/plans/2026-09-23-tdd-workflow-backport.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/claude_commit_gate.py — the PreToolUse Bash approval gate."""
import json
import os
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(REPO_ROOT, "hooks", "claude_commit_gate.py")


def run_hook(command, cwd=REPO_ROOT):
    """Run the gate with a Claude Code Bash hook event on stdin."""
    event = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    return subprocess.run(
        [sys.executable, HOOK],
        input=event, capture_output=True, text=True, cwd=cwd,
    )


def decision(result):
    """Parse the hook's stdout into its permission decision, or None."""
    if not result.stdout.strip():
        return None
    return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]


@pytest.mark.parametrize("command", [
    "git commit -m 'add parser'",
    "git commit",
    "git push origin main",
    "git push",
    "git -C sub commit -m x",
    "GIT_AUTHOR_NAME=x git commit --amend",
])
def test_commit_and_push_require_approval(command):
    result = run_hook(command)
    assert decision(result) == "ask"
    assert result.returncode == 0


@pytest.mark.parametrize("command", [
    "git status --short",
    "git diff --cached",
    "git log --oneline -5",
    "pytest tests/",
    "echo 'commit'",
    "git add -A",
])
def test_read_only_and_unrelated_commands_pass_silently(command):
    result = run_hook(command)
    assert decision(result) is None
    assert result.returncode == 0


def test_chained_commit_is_caught():
    """A commit hidden behind && must still be gated."""
    result = run_hook("git add -A && git commit -m 'sneak'")
    assert decision(result) == "ask"


def test_reason_explains_what_to_show_first():
    result = run_hook("git commit -m x")
    reason = json.loads(result.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
    assert "diff" in reason.lower()
    assert len(reason) > 20


def test_malformed_event_does_not_block_work(tmp_path):
    """A broken event is not a reason to stall the session — exit clean, say nothing."""
    result = subprocess.run(
        [sys.executable, HOOK],
        input="not json at all", capture_output=True, text=True, cwd=REPO_ROOT,
    )
    assert result.returncode == 0
    assert decision(result) is None


def test_missing_config_falls_back_to_default_patterns(tmp_path):
    """Run from a directory with no compliance_config.yaml — the gate still gates."""
    result = run_hook("git push", cwd=str(tmp_path))
    assert decision(result) == "ask"
