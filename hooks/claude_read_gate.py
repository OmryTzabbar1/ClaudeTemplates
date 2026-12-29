#!/usr/bin/env python3
# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Claude Code read gate.

  PostToolUse Read  -> `record`: remember which files were read this session.
  PreToolUse Edit|Write -> `check`: deny edits to a mapped module's files
  until that module's CONTEXT file has been read in the same session.
  PreToolUse Bash -> `check-bash`, PostToolUse Bash -> `record-bash`: the same
  rule for shell edits and shell reads (see bash_targets.py).

The file path comes from the hook event on stdin (tool_input.file_path); an
explicit path argument is still accepted for manual use. Paths are stored
project-relative so absolute tool paths match module_map's relative dirs.
Reads are keyed to the event's session_id, falling back to a 4-hour window.
"""
# fcntl is Unix-only (macOS/Linux). Replace with msvcrt or a
# cross-platform lock library if Windows support is ever needed.
import fcntl
import json
import os
import sys
import time

from bash_targets import read_paths, written_paths
from hook_io import (emit_deny, enter_project_root, load_config, path_from,
                     read_event, relative_to_root)

DEFAULT_SESSION_STATE = ".claude/session_reads.json"
# Fallback staleness window, used only when the event carries no session_id.
SESSION_TIMEOUT_SECONDS = 4 * 60 * 60


def fresh_state(session_id):
    return {"session_id": session_id, "timestamp": time.time(), "reads": {}}


def load_session_state(state_path, session_id):
    """Load session reads; start fresh on a new session, staleness or corruption."""
    try:
        with open(state_path, "r") as f:
            state = json.load(f)
    except (OSError, ValueError):
        return fresh_state(session_id)
    if not isinstance(state, dict):
        return fresh_state(session_id)
    if session_id and state.get("session_id") != session_id:
        return fresh_state(session_id)
    if time.time() - state.get("timestamp", 0) > SESSION_TIMEOUT_SECONDS:
        return fresh_state(session_id)
    state.setdefault("reads", {})
    return state


def save_session_state(state_path, state):
    os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
    tmp_path = state_path + f".{os.getpid()}.tmp"
    with open(tmp_path, "w") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp_path, state_path)


def find_module_for_file(file_path, module_map):
    """Return (module name, context file) for a project-relative path."""
    for module_name, module_info in (module_map or {}).items():
        source_dir = (module_info or {}).get("source_dir", "").rstrip("/")
        if source_dir and (file_path == source_dir or file_path.startswith(source_dir + "/")):
            return module_name, module_info.get("context_file", "")
    return None, None


def record_read(state_path, file_path, session_id):
    """Record a file read under an exclusive lock (hooks can run concurrently)."""
    lock_path = state_path + ".lock"
    os.makedirs(os.path.dirname(lock_path) or ".", exist_ok=True)
    with open(lock_path, "w") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            state = load_session_state(state_path, session_id)
            state["reads"][file_path] = time.time()
            save_session_state(state_path, state)
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def check_gate(state_path, target_file, module_map, session_id):
    """Return None if allowed, or the reason the edit is blocked."""
    module_name, context_file = find_module_for_file(target_file, module_map)
    if module_name is None:
        return None
    reads = load_session_state(state_path, session_id).get("reads", {})
    if context_file in reads:
        return None
    name = os.path.basename(context_file)
    return (
        f"⛔ READ GATE: {target_file} is in module '{module_name}'. Read "
        f"{context_file} first, then output:\n"
        f"CONTEXT READ: {name} | state: <phase> | last change: <date+desc> "
        f"| open tasks: <N>"
    )


def bash_paths(action, command, module_map, root):
    """Gated paths a command may write (check-bash), or CONTEXT files it shows (record-bash)."""
    modules = [m or {} for m in (module_map or {}).values()]
    if action == "check-bash":
        return written_paths(command, [m["source_dir"] for m in modules if m.get("source_dir")], root)
    return read_paths(command, [m["context_file"] for m in modules if m.get("context_file")], root)


def main():
    """Usage: claude_read_gate.py <check|record|check-bash|record-bash> [file_path]  (event on stdin)"""
    actions = ("check", "record", "check-bash", "record-bash")
    if len(sys.argv) < 2 or sys.argv[1] not in actions:
        print(f"Usage: claude_read_gate.py <{'|'.join(actions)}> [file_path]", file=sys.stderr)
        return 1
    action = sys.argv[1]
    event = read_event()
    root = enter_project_root(event)
    gate_config = load_config().get("read_gate") or {}
    module_map = gate_config.get("module_map")
    if action.endswith("-bash"):
        command = (event.get("tool_input") or {}).get("command") or ""
        paths = bash_paths(action, command, module_map, root)
    else:
        paths = [p for p in [relative_to_root(path_from(sys.argv, event), root)] if p]
    state_path = gate_config.get("session_state_file", DEFAULT_SESSION_STATE)
    session_id = event.get("session_id", "")
    for path in paths:
        if action.startswith("record"):
            record_read(state_path, path, session_id)
            continue
        reason = check_gate(state_path, path, module_map, session_id)
        if reason:
            emit_deny(reason)
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
