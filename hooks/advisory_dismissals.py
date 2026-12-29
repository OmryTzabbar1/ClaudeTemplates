# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-29-bash-gate-and-dismissals.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""The advisory dismissal log. A dismissal is keyed on the dismissed line's TEXT (plus file and
warning), not its line number, so it keeps silencing that line wherever edits move it, and it
can be seen to go stale when the line itself is gone. Shared by the advisory scan (which skips
dismissed lines) and the compliance monitor (which audits the log)."""
import json
import os
import time


def load_dismissals(dismissal_log):
    try:
        with open(dismissal_log, "r") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def line_text(file_path, line_num):
    """The stripped text of line line_num, or '' if the file or line is missing."""
    try:
        with open(file_path, "r", errors="ignore") as f:
            return next((l.strip() for i, l in enumerate(f, 1) if i == line_num), "")
    except OSError:
        return ""


def log_dismissal(dismissal_log, file_path, line_num, pattern, reason):
    """Append a dismissal, recording the line's current text."""
    os.makedirs(os.path.dirname(dismissal_log) or ".", exist_ok=True)
    dismissals = load_dismissals(dismissal_log)
    dismissals.append({"file": file_path, "line": line_num, "text": line_text(file_path, line_num),
                       "pattern": pattern, "reason": reason,
                       "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    with open(dismissal_log, "w") as f:
        json.dump(dismissals, f, indent=2)


def dismissed_keys(dismissals, file_path):
    """{(line text, warning)} dismissed for one file."""
    return {(d.get("text"), d.get("pattern")) for d in dismissals if d.get("file") == file_path}


def dismissal_problem(root, entry, least):
    """Why a dismissal no longer stands, or None: short reason, no text, or its line is gone."""
    if len((entry.get("reason") or "").strip()) < least:
        return "reason shorter than min_justification_length"
    if not entry.get("text"):
        return "no line text recorded (re-dismiss to key it on the line)"
    path = os.path.join(root, entry.get("file") or "")
    lines = open(path, errors="ignore").read().splitlines() if os.path.isfile(path) else []
    return None if entry["text"] in (l.strip() for l in lines) else "line no longer in the file"
