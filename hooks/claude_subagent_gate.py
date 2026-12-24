#!/usr/bin/env python3
# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""
Claude Code PreToolUse hook for the Agent tool: compliance injector.

Appends the CLAUDE.md compliance block + hooks/tdd_reminder.txt to the
subagent's own prompt (via updatedInput), unless the prompt already carries
a compliance marker or the subagent type is read-only. Never blocks.

Why updatedInput: Claude Code never shows stderr from an exit-0 hook to
anyone, so the previous stderr reminder was silently dropped. updatedInput
only applies with permissionDecision "allow"; Agent calls need no permission
prompt, and deny/ask rules are still evaluated (code.claude.com/docs/en/hooks).

Usage (in .claude/settings.json):
  PreToolUse Agent: python3 "$CLAUDE_PROJECT_DIR"/hooks/claude_subagent_gate.py
"""
import os
import sys

from hook_io import emit_updated_input, enter_project_root, read_event

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

CONFIG_PATH = "compliance_config.yaml"
# Subagents that cannot edit files gain nothing from TDD instructions.
DEFAULT_SKIP_TYPES = ["Explore", "Plan", "claude-code-guide", "web-fetch",
                      "statusline-setup"]


def load_tdd_reminder():
    """Load TDD discipline text from hooks/tdd_reminder.txt.

    Returns the text content, or an empty string with a warning
    printed to stderr if the file is missing.
    """
    path = os.path.join("hooks", "tdd_reminder.txt")  # cwd is project root
    if os.path.exists(path):
        with open(path, "r") as f:
            return f.read()
    return ""


def load_skip_types():
    """subagent_gate.skip_subagent_types from config, else the defaults."""
    if yaml is None or not os.path.exists(CONFIG_PATH):
        return DEFAULT_SKIP_TYPES
    try:
        with open(CONFIG_PATH, "r") as f:
            gate = (yaml.safe_load(f) or {}).get("subagent_gate") or {}
    except (OSError, yaml.YAMLError):
        return DEFAULT_SKIP_TYPES
    return gate.get("skip_subagent_types", DEFAULT_SKIP_TYPES)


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


COMPLIANCE_MARKERS = [
    "CLAUDE.md",
    "CONTEXT READ:",
    "Pre-Completion Compliance",
    "MANDATORY FIRST STEPS",
]


def main():
    """Append the reminder to the subagent prompt when needed. Always exits 0."""
    event = read_event()
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict) or not tool_input.get("prompt"):
        return 0
    enter_project_root(event)
    prompt = tool_input["prompt"]
    if any(marker in prompt for marker in COMPLIANCE_MARKERS):
        return 0
    if tool_input.get("subagent_type") in load_skip_types():
        return 0
    updated = dict(tool_input, prompt=prompt + "\n\n" + build_reminder())
    emit_updated_input(updated, "Project compliance + TDD reminder appended (CLAUDE.md).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
