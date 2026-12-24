# Area: Hooks
# PRD: docs/superpowers/specs/2026-04-10-total-damage-counter-design.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""
Claude Code PreToolUse advisory hook for Agent tool.
Injects CLAUDE.md compliance + TDD discipline reminders into every
subagent dispatch via stderr. Advisory only — always exits 0 (allow).
Does NOT block dispatches. The name "gate" is historical; this is
a reminder injector, not a blocker.

Input: reads hook event JSON from stdin (Claude Code standard).
Output: prints reminder to stderr if prompt lacks compliance markers.

Usage (in .claude/settings.json):
  PreToolUse Agent: python3 hooks/claude_subagent_gate.py
"""
import json
import os
import sys


def load_tdd_reminder():
    """Load TDD discipline text from hooks/tdd_reminder.txt.

    Returns the text content, or an empty string with a warning
    printed to stderr if the file is missing.
    """
    # Claude Code hooks run from project root (cwd)
    path = os.path.join(os.getcwd(), "hooks", "tdd_reminder.txt")
    if os.path.exists(path):
        with open(path, "r") as f:
            return f.read()
    print("WARNING: hooks/tdd_reminder.txt not found — "
          "TDD reminder will not be injected", file=sys.stderr)
    return ""


COMPLIANCE_BLOCK = """
=== MANDATORY SUBAGENT COMPLIANCE (from PreToolUse hook) ===

HARD REQUIREMENT: Do NOT begin writing any code until you have
completed ALL of the following steps. This is enforced by project
policy (CLAUDE.md).

1. READ `/CLAUDE.md` — contains all project rules (TDD, 150-line
   limit, no hardcoded values, file headers). Output confirmation.

2. READ `CONTEXT.md` — project architecture, file maps, interface
   contracts. Output: CONTEXT READ: CONTEXT.md | state: <phase>
   | last change: <date> | open tasks: <N>

3. READ the `ContextModuleDocumentation/CONTEXT_*.md` for every
   module you will touch. Output CONTEXT READ for each BEFORE any
   Edit or Write calls.

4. If creating a new module, create its CONTEXT_*.md FIRST using
   the template at CONTEXT_MODULE.md.

5. BEFORE REPORTING DONE: Run the Pre-Completion Compliance
   Checklist from CLAUDE.md Tier 3. Verify:
   - Every source file has a corresponding test file (TDD)
   - All files under 150 lines
   - No hardcoded values (use config/constants)
   - Every file has Area/PRD/NOTE header
   - All new files registered in CONTEXT.md and module CONTEXT_*.md
   - Line counts in docs match actual wc -l

Failure to follow these steps will result in compliance violations
that must be fixed in a separate pass.

=== END MANDATORY COMPLIANCE ===
"""


def build_reminder():
    """Build the full compliance + TDD reminder message."""
    tdd = load_tdd_reminder()
    if tdd:
        return COMPLIANCE_BLOCK + "\n" + tdd
    return COMPLIANCE_BLOCK


def read_prompt_from_stdin():
    """Read the Agent prompt from Claude Code hook stdin JSON.

    Claude Code passes PreToolUse hook data as JSON on stdin:
    {"tool_name": "Agent", "tool_input": {"prompt": "..."}, ...}
    """
    try:
        raw = sys.stdin.read()
        if not raw:
            return ""
        hook_data = json.loads(raw)
        tool_input = hook_data.get("tool_input", {})
        return tool_input.get("prompt", "")
    except (json.JSONDecodeError, ValueError, EOFError, IOError):
        return ""


COMPLIANCE_MARKERS = [
    "CLAUDE.md",
    "CONTEXT READ:",
    "Pre-Completion Compliance",
    "MANDATORY FIRST STEPS",
]


def main():
    """Emit advisory reminder for Agent tool calls. Always exits 0."""
    prompt = read_prompt_from_stdin()

    if any(marker in prompt for marker in COMPLIANCE_MARKERS):
        sys.exit(0)

    reminder = build_reminder()
    print(reminder, file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
