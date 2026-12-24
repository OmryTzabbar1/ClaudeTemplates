# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/claude_token_monitor.py, driven exactly as Claude Code drives it.

The fixture config sets warning_threshold=50, hard_limit=100, tokens_per_word=1.
"""
from conftest import file_event, hook_output

HOOK = "claude_token_monitor.py"


def post(path):
    return file_event("Write", path, event="PostToolUse")


def test_warning_reaches_claude(project, run_hook):
    doc = project / "CONTEXT.md"
    doc.write_text("word " * 60)
    out = hook_output(run_hook(HOOK, post(doc), project))
    assert out["hookEventName"] == "PostToolUse"
    assert "TOKEN WARNING" in out["additionalContext"]


def test_limit_message_uses_configured_limit(project, run_hook):
    doc = project / "ContextModuleDocumentation" / "CONTEXT_ingest.md"
    doc.write_text("word " * 120)
    out = hook_output(run_hook(HOOK, post(doc), project))
    assert "TOKEN LIMIT" in out["additionalContext"]
    assert "100-token" in out["additionalContext"]


def test_unmonitored_file_is_silent(project, run_hook):
    doc = project / "NOTES.md"
    doc.write_text("word " * 500)
    assert hook_output(run_hook(HOOK, post(doc), project)) is None


def test_small_monitored_file_is_silent(project, run_hook):
    doc = project / "CLAUDE.md"
    doc.write_text("word " * 10)
    assert hook_output(run_hook(HOOK, post(doc), project)) is None
