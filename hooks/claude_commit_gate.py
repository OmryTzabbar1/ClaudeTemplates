#!/usr/bin/env python3
# Area: Hooks
# PRD: docs/superpowers/plans/2026-09-23-tdd-workflow-backport.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Claude Code PreToolUse hook for the Bash tool: commit/push approval gate.

Intercepts history-writing git commands (commit, push, and anything else
listed in compliance_config.yaml -> commit_gate.patterns) and returns an
"ask" permission decision, so the agent must show the staged diff and the
proposed commit message and get explicit approval first.

Read-only git commands and everything else pass silently. A malformed
event or a missing config never blocks work: the gate falls back to its
documented default patterns and always exits 0.

Input:  hook event JSON on stdin (Claude Code standard).
Output: permission decision JSON on stdout, or nothing.

Usage (in .claude/settings.json):
  PreToolUse Bash: python3 hooks/claude_commit_gate.py
"""
import json
import os
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover - yaml ships with the other hooks
    yaml = None

CONFIG_PATH = "compliance_config.yaml"

# Documented fallbacks — used only when compliance_config.yaml is absent or
# has no commit_gate section (e.g. the hook copied into a bare directory).
DEFAULT_PATTERNS = [
    r"\bgit\b[^;&|]*\b(commit|push)\b",
]
DEFAULT_REASON = (
    "Project rule: show the staged diff and the proposed commit message, "
    "then get explicit approval before committing or pushing."
)


def load_gate_config():
    """Return (patterns, reason) from compliance_config.yaml, or the defaults."""
    if yaml is None or not os.path.exists(CONFIG_PATH):
        return DEFAULT_PATTERNS, DEFAULT_REASON
    try:
        with open(CONFIG_PATH, "r") as f:
            config = yaml.safe_load(f) or {}
    except (OSError, yaml.YAMLError):
        return DEFAULT_PATTERNS, DEFAULT_REASON

    gate = config.get("commit_gate") or {}
    patterns = gate.get("patterns") or DEFAULT_PATTERNS
    reason = gate.get("reason") or DEFAULT_REASON
    return patterns, reason


def read_command():
    """Extract the Bash command from the hook event on stdin.

    Returns an empty string for anything unparseable — a broken event is
    not a reason to stall the session.
    """
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return ""
    if not isinstance(event, dict):
        return ""
    tool_input = event.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return ""
    return tool_input.get("command") or ""


def needs_approval(command, patterns):
    """True when the command matches any gated pattern."""
    for pattern in patterns:
        try:
            if re.search(pattern, command):
                return True
        except re.error:
            continue  # A bad pattern in config disables itself, nothing else
    return False


def ask(reason):
    """Emit the PreToolUse 'ask' decision Claude Code understands."""
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }))


def main():
    command = read_command()
    if not command:
        return 0
    patterns, reason = load_gate_config()
    if needs_approval(command, patterns):
        ask(reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
