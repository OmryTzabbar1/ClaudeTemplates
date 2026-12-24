#!/usr/bin/env python3
# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Claude Code PostToolUse hook: token size monitor.

Checks if edited .md files exceed a token threshold that would prevent
subagents from reading them. Warns before the file becomes unreadable.

Token estimation: ~1.5 tokens per word. This is intentionally higher
than the typical ~1.3 for prose because monitored files often contain
code blocks, backtick fences, long identifiers, and special characters
that tokenize less efficiently. Still an estimate — actual token count
depends on the model's tokenizer.

Default subagent read limit: 10000 tokens; warning at 8000. Override in
compliance_config.yaml -> token_monitor. The path comes from the hook event
on stdin; findings reach Claude as PostToolUse additionalContext JSON.
"""
import os
import sys

import yaml

from hook_io import emit_context, enter_project_root, path_from, read_event

CONFIG_PATH = "compliance_config.yaml"


def load_limits():
    """Load token limits from config, with hardcoded fallbacks."""
    try:
        with open(CONFIG_PATH, "r") as f:
            config = yaml.safe_load(f) or {}
        monitor = config.get("token_monitor", {})
        return (
            monitor.get("hard_limit", 10000),
            monitor.get("warning_threshold", 8000),
            monitor.get("tokens_per_word", 1.5),
        )
    except (OSError, IOError, yaml.YAMLError):
        return 10000, 8000, 1.5


# Only monitor these critical files that subagents must read
MONITORED_PATTERNS = [
    "CLAUDE.md",
    "CONTEXT.md",
    "CONTEXT_FILEMAP.md",
    "ContextModuleDocumentation/CONTEXT_",
]


def estimate_tokens(text, tokens_per_word):
    """Estimate token count from text content."""
    return int(len(text.split()) * tokens_per_word)


def is_monitored(file_path):
    """Check if the file matches a monitored pattern."""
    for pattern in MONITORED_PATTERNS:
        if pattern in file_path:
            return True
    return False


def check_file(file_path, limits):
    """Check if a monitored .md file exceeds the token threshold."""
    hard_limit, warning_threshold, tokens_per_word = limits
    if not file_path.endswith(".md"):
        return None
    if not is_monitored(file_path):
        return None
    if not os.path.exists(file_path):
        return None

    with open(file_path, "r") as f:
        content = f.read()

    tokens = estimate_tokens(content, tokens_per_word)
    lines = len(content.splitlines())

    if tokens >= hard_limit:
        return (
            f"TOKEN LIMIT: {os.path.basename(file_path)} has ~{tokens} tokens "
            f"({lines} lines) — EXCEEDS the {hard_limit}-token subagent read limit. "
            f"Subagents will fail to read this file. "
            f"Extract content to a separate file immediately."
        )
    if tokens >= warning_threshold:
        return (
            f"TOKEN WARNING: {os.path.basename(file_path)} has ~{tokens} tokens "
            f"({lines} lines) — approaching the {hard_limit}-token subagent read limit. "
            f"Consider extracting large sections to separate files."
        )
    return None


def main():
    """Entry point: python3 hooks/claude_token_monitor.py [file_path] (event on stdin)."""
    event = read_event()
    enter_project_root(event)
    file_path = path_from(sys.argv, event, index=1)
    if file_path:
        warning = check_file(file_path, load_limits())
        if warning:
            emit_context("PostToolUse", warning)
    return 0  # Advisory only — never blocks


if __name__ == "__main__":
    sys.exit(main())
