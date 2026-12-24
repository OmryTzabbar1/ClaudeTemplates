#!/usr/bin/env python3
# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Claude Code PostToolUse hook: advisory scanner.
Scans files after Edit/Write for hardcoded value patterns (non-blocking)
and line count approaching the limit (90%+). Reads from compliance_config.yaml.

The edited path comes from the hook event on stdin (tool_input.file_path).
Findings reach Claude as PostToolUse additionalContext JSON — plain stdout
on exit 0 is never shown to the model.
"""
import json
import os
import re
import sys
import time
from hook_io import (emit_context, enter_project_root, is_source_file, load_config,
                     path_from, read_event, relative_to_root)




def scan_hardcoded(file_path, warn_patterns):
    """Scan file for advisory hardcoded value patterns."""
    matches = []
    try:
        with open(file_path, "r", errors="ignore") as f:
            for i, line in enumerate(f, 1):
                for pattern_def in warn_patterns:
                    pattern = pattern_def["pattern"]
                    description = pattern_def["description"]
                    if re.search(pattern, line):
                        matches.append((i, line.rstrip(), description))
    except (OSError, IOError):
        pass  # Skip unreadable files silently
    return matches


def check_line_count(file_path, max_lines):
    """Check if file is approaching line limit."""
    try:
        with open(file_path, "r", errors="ignore") as f:
            count = sum(1 for _ in f)
    except (OSError, IOError):
        return None
    threshold = int(max_lines * 0.9)  # Warn at 90%
    if count >= threshold:
        return count, max_lines - count
    return None


def log_dismissal(dismissal_log, file_path, line_num, pattern, reason):
    """Append a dismissal to the advisory dismissals log."""
    os.makedirs(os.path.dirname(dismissal_log), exist_ok=True)

    dismissals = []
    if os.path.exists(dismissal_log):
        with open(dismissal_log, "r") as f:
            dismissals = json.load(f)

    dismissals.append({
        "file": file_path,
        "line": line_num,
        "pattern": pattern,
        "reason": reason,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    })

    with open(dismissal_log, "w") as f:
        json.dump(dismissals, f, indent=2)


def run_scan(file_path, config):
    """Collect advisory findings for one file; returns the message or ''."""
    advisory = config.get("advisory") or {}
    warn_patterns = (advisory.get("hardcoded_values") or {}).get("warn", [])
    max_lines = (config.get("pre_commit") or {}).get("max_file_lines", 150)
    out = []
    matches = scan_hardcoded(file_path, warn_patterns)
    if matches:
        out.append(f"⚠ ADVISORY: {file_path}")
        out += [f"  Line {n}: {text}  → {desc}" for n, text, desc in matches]
        out.append("Review each warning. Fix or DISMISS before your next tool call.")
    result = check_line_count(file_path, max_lines)
    if result:
        count, remaining = result
        out.append(f"⚠ LINE COUNT: {file_path} is {count} lines "
                   f"(limit: {max_lines}, {remaining} remaining)")
    return "\n".join(out)


def run_dismiss(args, config):
    """dismiss <file>:<line> <pattern> <reason> — returns the exit code."""
    if len(args) < 3:
        print("Usage: dismiss <file>:<line> <pattern> <reason>", file=sys.stderr)
        return 1
    file_line, pattern, reason = args[0], args[1], args[2]
    try:
        file_path, line_num_str = file_line.rsplit(":", 1)
        line_num = int(line_num_str)
    except (ValueError, TypeError):
        print(f"⛔ Invalid format: expected file:line, got '{file_line}'", file=sys.stderr)
        return 1
    advisory = config.get("advisory") or {}
    dismissal_log = advisory.get("dismissal_log", ".claude/advisory_dismissals.json")
    min_length = advisory.get("min_justification_length", 20)
    if len(reason) < min_length:
        print(f"⛔ Justification too short ({len(reason)} chars, minimum {min_length})")
        return 1
    log_dismissal(dismissal_log, file_path, line_num, pattern, reason)
    print(f"✓ Dismissal logged for {file_path}:{line_num}")
    return 0


def main():
    """Usage: scan [file_path] (event on stdin) | dismiss <file>:<line> <pattern> <reason>."""
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action not in ("scan", "dismiss"):
        print("Usage: claude_advisory_scan.py <scan|dismiss> <args...>", file=sys.stderr)
        return 1
    event = read_event() if action == "scan" else {}
    root = enter_project_root(event)
    config = load_config()
    if action == "dismiss":
        return run_dismiss(sys.argv[2:], config)
    file_path = relative_to_root(path_from(sys.argv, event), root)
    if file_path and os.path.exists(file_path) and is_source_file(file_path, config):
        message = run_scan(file_path, config)
        if message:
            emit_context("PostToolUse", message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
