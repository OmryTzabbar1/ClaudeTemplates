# Read gate for Bash; dismissals keyed on line text

Version: 1.0.0

**Problem 1 — shell edits bypassed the read gate.** The gate was bound to `Edit|Write|NotebookEdit` only, so a `sed -i`, a heredoc or an inline Python `open(p, "w")` could change a module's files without its CONTEXT file having been read; reading a CONTEXT file with `cat` or `sed -n` did not count either. Found in the NBA project (2026-12-29), where most edits were made this way.

**Problem 2 — dismissals drifted.** A dismissal recorded `file:line`. Edits moved the line, so the log pointed at the wrong code; the scan never read the log, so a dismissed warning came back on every edit; and nothing noticed when the dismissed code was deleted.

**Design.**
- `hooks/bash_targets.py`: a conservative heuristic over the command text. If it mentions a gated path (a `read_gate.module_map` source dir; absolute paths made root-relative) and contains any write marker (redirect other than to `/dev/null` or `&N`, `sed -i`, `perl -i`, `tee`, `cp/mv/rm/truncate/install`, `git mv/rm/checkout/restore`, `open(..., "w"|"a"|"x")`, `.write(`, `shutil.copy/move`), every gated path it mentions counts as written. A command that shows a CONTEXT file with `cat`, `sed -n`, `head`, `tail`, `less`, `more`, `bat` or `nl`, and writes nothing, counts as reading it. False alarms (e.g. a read-only heredoc that compares with `>` and names a module file) cost one CONTEXT read; that trade is deliberate.
- `hooks/claude_read_gate.py`: `check-bash` (PreToolUse Bash, after the commit gate) and `record-bash` (PostToolUse Bash).
- `hooks/advisory_dismissals.py`: a dismissal stores the stripped text of its line. The scan skips warnings whose (file, line text, warning description) is dismissed. The compliance check fails a dismissal with a short reason, with no text (logged before this change: re-dismiss), or whose text is no longer in the file.

**Tests.** `tests/test_bash_targets.py` (4), `tests/test_claude_read_gate.py` (+2), `tests/test_advisory_dismissals.py` (2), `tests/test_claude_advisory_scan.py` (+1), `tests/test_compliance_checks.py` (+1, one extended). Suite 87 → 97.
