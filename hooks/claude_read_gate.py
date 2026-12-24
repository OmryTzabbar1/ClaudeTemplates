#!/usr/bin/env python3
# Area: Hooks
# PRD: docs/superpowers/plans/2026-04-06-core-game-systems.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Claude Code PreToolUse hook: read gate.
Blocks Edit/Write on module source files until the agent has read the
module's CONTEXT file. Reads module_map from compliance_config.yaml.
Tracks session state in .claude/session_reads.json.
"""
# fcntl is Unix-only (macOS/Linux). This project targets macOS.
# If Windows support is ever needed, replace with msvcrt or a
# cross-platform lock library.
import fcntl
import json
import os
import sys
import time
import yaml


CONFIG_PATH = "compliance_config.yaml"
DEFAULT_SESSION_STATE = ".claude/session_reads.json"
# Sessions older than 4 hours are considered stale
SESSION_TIMEOUT_SECONDS = 4 * 60 * 60


def load_config():
    try:
        with open(CONFIG_PATH, "r") as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        print(f"Error: {CONFIG_PATH} not found in {os.getcwd()}",
              file=sys.stderr)
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"Error: invalid YAML in {CONFIG_PATH}: {e}",
              file=sys.stderr)
        sys.exit(1)


def load_session_state(state_path):
    """Load session reads; wipe if stale or corrupted."""
    if not os.path.exists(state_path):
        return {"timestamp": time.time(), "reads": {}, "confirmations": []}

    try:
        with open(state_path, "r") as f:
            state = json.load(f)
    except (json.JSONDecodeError, ValueError):
        # Corrupted file (likely from concurrent write race) — reset
        return {"timestamp": time.time(), "reads": {}, "confirmations": []}

    # Wipe if stale (from prior/crashed session)
    age = time.time() - state.get("timestamp", 0)
    if age > SESSION_TIMEOUT_SECONDS:
        return {"timestamp": time.time(), "reads": {}, "confirmations": []}

    return state


def save_session_state(state_path, state):
    os.makedirs(os.path.dirname(state_path), exist_ok=True)
    tmp_path = state_path + f".{os.getpid()}.tmp"
    with open(tmp_path, "w") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp_path, state_path)


def find_module_for_file(file_path, module_map):
    """Return the module name and context file for a given source file."""
    for module_name, module_info in module_map.items():
        source_dir = module_info.get("source_dir", "")
        # Ensure trailing separator so 'Tower' doesn't match 'Towers'
        prefix = source_dir if source_dir.endswith(os.sep) else source_dir + os.sep
        if file_path.startswith(prefix) or file_path == source_dir:
            return module_name, module_info.get("context_file", "")
    return None, None


def record_read(state_path, file_path):
    """Record a file read. Uses file locking for concurrency safety."""
    lock_path = state_path + ".lock"
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    with open(lock_path, "w") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            state = load_session_state(state_path)
            state["reads"][file_path] = time.time()
            save_session_state(state_path, state)
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def check_gate(state_path, target_file, module_map):
    """Returns None if allowed, or error message if blocked."""
    module_name, context_file = find_module_for_file(target_file, module_map)

    # File not in any mapped module — allow
    if module_name is None:
        return None

    state = load_session_state(state_path)

    # Check if CONTEXT file was read
    if context_file not in state.get("reads", {}):
        return (
            f"⛔ READ GATE: You are editing {target_file} but have not confirmed "
            f"reading {os.path.basename(context_file)}. Read the file and output:\n"
            f"CONTEXT READ: {os.path.basename(context_file)} | state: <phase> "
            f"| last change: <date+desc> | open tasks: <N>"
        )

    return None


def main():
    """Usage: claude_read_gate.py <check|record> <file_path>"""
    if len(sys.argv) < 3:
        print("Usage: claude_read_gate.py <check|record> <file_path>", file=sys.stderr)
        sys.exit(1)

    action = sys.argv[1]
    file_path = sys.argv[2]

    config = load_config()
    read_gate_config = config.get("read_gate", {})
    module_map = read_gate_config.get("module_map", {}) or {}
    state_path = read_gate_config.get("session_state_file", DEFAULT_SESSION_STATE)

    if action == "record":
        record_read(state_path, file_path)
    elif action == "check":
        error = check_gate(state_path, file_path, module_map)
        if error:
            print(error)
            sys.exit(1)
    else:
        print(f"Unknown action: {action}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
