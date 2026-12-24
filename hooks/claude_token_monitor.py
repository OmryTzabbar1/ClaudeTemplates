#!/usr/bin/env python3
# Area: Hooks
# PRD: docs/superpowers/plans/2026-04-06-core-game-systems.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Claude Code PostToolUse hook: token size monitor.

Checks if edited .md files exceed a token threshold that would prevent
subagents from reading them. Warns before the file becomes unreadable.

Token estimation: ~1.5 tokens per word. This is intentionally higher
than the typical ~1.3 for prose because monitored files often contain
code blocks, backtick fences, long identifiers, and special characters
that tokenize less efficiently. Still an estimate — actual token count
depends on the model's tokenizer.

Subagent read limit: 10000 tokens (from GameConfigDefaults pattern).
Warning threshold: 8000 tokens (80% of limit).
"""
import os
import sys
import yaml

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


# Loaded once at import time. Config changes after import won't take
# effect until the hook process is re-invoked (each hook call is a
# fresh process, so this is effectively per-invocation).
HARD_LIMIT_TOKENS, WARNING_THRESHOLD_TOKENS, TOKENS_PER_WORD = load_limits()

# Only monitor these critical files that subagents must read
MONITORED_PATTERNS = [
    "CLAUDE.md",
    "CONTEXT.md",
    "CONTEXT_FILEMAP.md",
    "ContextModuleDocumentation/CONTEXT_",
]


def estimate_tokens(text):
    """Estimate token count from text content."""
    words = len(text.split())
    return int(words * TOKENS_PER_WORD)


def is_monitored(file_path):
    """Check if the file matches a monitored pattern."""
    for pattern in MONITORED_PATTERNS:
        if pattern in file_path:
            return True
    return False


def check_file(file_path):
    """Check if a .md file exceeds the token threshold."""
    if not file_path.endswith(".md"):
        return None
    if not is_monitored(file_path):
        return None
    if not os.path.exists(file_path):
        return None

    with open(file_path, "r") as f:
        content = f.read()

    tokens = estimate_tokens(content)
    lines = len(content.splitlines())

    if tokens >= HARD_LIMIT_TOKENS:
        return (
            f"TOKEN LIMIT: {os.path.basename(file_path)} has ~{tokens} tokens "
            f"({lines} lines) — EXCEEDS the 10000-token subagent read limit. "
            f"Subagents will fail to read this file. "
            f"Extract content to a separate file immediately."
        )
    if tokens >= WARNING_THRESHOLD_TOKENS:
        return (
            f"TOKEN WARNING: {os.path.basename(file_path)} has ~{tokens} tokens "
            f"({lines} lines) — approaching the 10000-token subagent read limit. "
            f"Consider extracting large sections to separate files."
        )
    return None


def main():
    """Entry point: python3 hooks/claude_token_monitor.py <file_path>"""
    if len(sys.argv) < 2:
        sys.exit(0)

    file_path = sys.argv[1]
    warning = check_file(file_path)
    if warning:
        print(warning)
        # Non-blocking — exit 0 so it's advisory, not a gate
    sys.exit(0)


if __name__ == "__main__":
    main()
