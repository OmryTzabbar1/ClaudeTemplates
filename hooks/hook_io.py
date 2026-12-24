#!/usr/bin/env python3
# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Shared I/O for Claude Code hooks.

How Claude Code talks to a command hook (code.claude.com/docs/en/hooks):
  - The event arrives as JSON on stdin. There is NO $FILE_PATH variable;
    the path is tool_input.file_path (tool_input.notebook_path for notebooks).
  - CLAUDE_PROJECT_DIR is set to the project root. The process cwd is the
    agent's cwd, which can drift, so hooks must not assume cwd == root.
  - Claude never sees stderr from exit 0, nor plain stdout from PreToolUse /
    PostToolUse. Text reaches Claude via hookSpecificOutput JSON on stdout:
    additionalContext (PostToolUse) or permissionDecisionReason (PreToolUse).
  - Exit 1 does not block. To block, exit 0 with permissionDecision "deny".
"""
import json
import os
import sys


def load_config(path="compliance_config.yaml"):
    """Parsed compliance_config.yaml, or {} — a broken config never stalls a session."""
    try:
        import yaml
        with open(path, "r") as f:
            return yaml.safe_load(f) or {}
    except Exception:  # missing file, bad YAML, or PyYAML not installed
        return {}


def read_event(stream=None):
    """Return the hook event dict from stdin, or {} if absent or unusable."""
    stream = sys.stdin if stream is None else stream
    try:
        raw = stream.read()
        event = json.loads(raw) if raw.strip() else {}
    except (ValueError, OSError):
        return {}
    return event if isinstance(event, dict) else {}


def tool_file_path(event):
    """The file a file-path tool (Read/Edit/Write/NotebookEdit) acted on."""
    tool_input = event.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return ""
    return tool_input.get("file_path") or tool_input.get("notebook_path") or ""


def project_root(event=None):
    """CLAUDE_PROJECT_DIR, else the event's cwd, else the process cwd."""
    root = os.environ.get("CLAUDE_PROJECT_DIR")
    if root:
        return root
    if event and event.get("cwd"):
        return event["cwd"]
    return os.getcwd()


def enter_project_root(event=None):
    """chdir to the project root so config-relative paths resolve."""
    root = project_root(event)
    try:
        os.chdir(root)
    except OSError:
        pass
    return root


def relative_to_root(path, root):
    """Project-relative POSIX path for files inside root; others unchanged."""
    if not path or not os.path.isabs(path):
        return path.replace(os.sep, "/") if path else path
    real_root = os.path.realpath(root)
    real_path = os.path.realpath(path)
    if real_path == real_root or real_path.startswith(real_root + os.sep):
        return os.path.relpath(real_path, real_root).replace(os.sep, "/")
    return path


def is_source_file(rel_path, config):
    """Same scope as the pre-commit gate: under a source_dir, not in an exclude_dir.

    rel_path must be project-relative (see relative_to_root). With no
    source_dirs configured every file counts as source.
    """
    pre = config.get("pre_commit") or {}
    source_dirs = pre.get("source_dirs") or []
    if source_dirs and not any(rel_path.startswith(d) for d in source_dirs):
        return False
    parts = rel_path.split("/")[:-1]
    return not any(d.strip("/") in parts for d in pre.get("exclude_dirs") or [])


def path_from(argv, event, index=2):
    """Explicit argv path if given and non-empty, else the event's path."""
    if len(argv) > index and argv[index]:
        return argv[index]
    return tool_file_path(event)


def emit_context(event_name, text):
    """Put text in front of Claude alongside the tool result."""
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": event_name, "additionalContext": text}}))


def emit_deny(reason):
    """Block a PreToolUse call; reason is shown to Claude."""
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))


def emit_updated_input(tool_input, reason):
    """Rewrite a PreToolUse call's input. 'allow' is required for it to apply."""
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "allow",
        "permissionDecisionReason": reason,
        "updatedInput": tool_input}}))
