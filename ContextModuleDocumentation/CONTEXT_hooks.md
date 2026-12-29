# ContextModuleDocumentation/CONTEXT_hooks.md

Version: 1.11.0

---

## Module Summary

The `hooks` module (`hooks/`) provides enforcement scripts for git pre-commit gates and Claude Code tool-use hooks. It owns the YAML config parser fallback (`parse_config.py`), the git pre-commit hard gate (`pre-commit`), and the Claude Code read gate and advisory scanner. It does NOT own policy definitions — those live in `compliance_config.yaml`.

---

## Current Module State

**stable** — All hooks implemented with full test coverage; `pre-commit`, `claude_read_gate.py`, and `claude_advisory_scan.py` all created.

---

## Recent Changes

- **2026-12-29:** Bash gate and content-keyed dismissals (plan: `docs/superpowers/plans/2026-12-29-bash-gate-and-dismissals.md`). Shell edits bypassed the read gate; dismissals were pinned to line numbers that drift, and the scan never consulted them. New `bash_targets.py` (53): which gated paths a Bash command may write, which CONTEXT files it shows. `claude_read_gate.py` 126 → 142: `check-bash` (PreToolUse Bash) and `record-bash` (PostToolUse Bash). New `advisory_dismissals.py` (54): a dismissal stores its line's text; the scan skips dismissed (file, text, warning) wherever the line moves (`claude_advisory_scan.py` 136 → 117); the compliance check fails dismissals whose line is gone or that recorded no text (`compliance_checks.py` → 139). Suite 87 → 97.
- **2026-12-29:** Compliance monitor made real (plan: `docs/superpowers/plans/2026-12-29-compliance-monitor.md`). `agents/compliance_monitor.md` described six checks but nothing ever ran them, so `.claude/last_compliance_report.json` was never written. Added `compliance_checks.py` (135) and `compliance_docs.py` (81) — the six checks as deterministic code, skipping history sections — and `claude_compliance_monitor.py` (104): SessionStart records the session's base commit and shows Claude the last report's failures; Stop writes the report and tells the user in one line when a check fails (never blocks); `report` prints it on demand. `settings.json` + `setup.sh` wire SessionStart and Stop. Suite 71 → 87.
- **2026-12-23:** Hook I/O fix (plan: `docs/superpowers/plans/2026-12-23-hook-stdin-io.md`). Four hooks were silent no-ops: `settings.json` passed `$FILE_PATH`, which Claude Code never sets (events arrive as JSON on stdin), exit 1 never blocks, and exit-0 stdout/stderr never reach the model. Added `hook_io.py` (123 lines); rewrote I/O in `claude_read_gate.py` (126, now session-keyed and project-relative), `claude_advisory_scan.py` (136), `claude_token_monitor.py` (112), `claude_subagent_gate.py` (132, now injects via `updatedInput`). Added `tests/conftest.py` + 5 test files; suite 26 → 71. Advisory scan now scoped to `source_dirs` (as pre-commit is) via `hook_io.is_source_file` — it had flagged docs against the source-file line cap the moment it started working.
- **2026-09-24:** `pre-commit` (285→287 lines) — URL and IP literal checks now
  skip `*config*.yaml` / `*config*.yml`. Found downstream: the hook blocked SEC
  endpoints in a project's `config.yaml`, which is the one place Tier 1 rule 3
  says endpoints belong, leaving nowhere legitimate to put them.
- **2026-09-23:** Added `claude_commit_gate.py` (112 lines) — PreToolUse Bash hook returning an `ask` permission decision for `git commit` / `git push`, so history is never written without the user seeing the staged diff and message. Patterns and reason come from `compliance_config.yaml → commit_gate:`, with documented fallbacks for a bare directory. Tested by `tests/test_claude_commit_gate.py` (16 tests). File map refreshed against `wc -l` — the previous map was missing `claude_token_monitor.py` and `tdd_reminder.txt` and carried stale counts.
- **2026-04-06:** `claude_subagent_gate.py` — Created PreToolUse hook for Agent tool; injects CLAUDE.md compliance into subagent dispatches (97 lines)
- **2026-04-06:** `pre-commit` — Added hardcoded Color() detection for C# non-config files; strict TDD check (all .cs files need tests, no heuristic skip)
- **2026-04-05:** `claude_advisory_scan.py` — Created Claude Code PostToolUse advisory scanner (149 lines)
- **2026-04-05:** `claude_read_gate.py` — Created Claude Code PreToolUse read gate hook (127 lines)
- **2026-04-05:** `parse_config.py` — Created YAML dotted-key resolver for shell hook fallback (60 lines)
- **2026-04-05:** `tests/test_parse_config.py` — Created TDD test suite, 10 tests (88 lines)
- **2026-04-05:** `hooks/pre-commit` — Created git pre-commit hard gate (237 lines)
- **2026-04-05:** Created module.

---

## Pending Tasks

- [x] Create `hooks/pre-commit` (Task 6)
- [x] Create `hooks/claude_read_gate.py` (Task 7)
- [x] Create `hooks/claude_advisory_scan.py` (Task 8)

---

## Architecture & File Map

```
hooks/
├── pre-commit                ( 287 lines)  — git pre-commit hard gate; enforces headers, line limit, no hardcoded values, TDD, Color check
├── hook_io.py                ( 123 lines)  — shared Claude Code hook I/O: stdin event, project root, deny/additionalContext/updatedInput JSON
├── parse_config.py           (  72 lines)  — YAML dotted-key resolver; outputs shell-friendly values
├── claude_read_gate.py       ( 142 lines)  — PreToolUse Edit|Write (check) and Bash (check-bash) deny until module CONTEXT read this session; PostToolUse Read (record) and Bash (record-bash) record
├── bash_targets.py           (  53 lines)  — conservative heuristic: gated paths a Bash command may write; CONTEXT files it shows
├── claude_advisory_scan.py   ( 117 lines)  — PostToolUse advisory hardcoded-pattern + line-count scan → additionalContext; skips dismissed lines
├── advisory_dismissals.py    (  54 lines)  — dismissal log keyed on line text: log, load, dismissed_keys, dismissal_problem (stale check)
├── claude_subagent_gate.py   ( 132 lines)  — PreToolUse Agent; appends compliance + TDD reminder to subagent prompt via updatedInput
├── claude_token_monitor.py   ( 112 lines)  — PostToolUse; warns when critical .md files approach the subagent read ceiling
├── claude_commit_gate.py     ( 112 lines)  — PreToolUse Bash; returns an "ask" decision for git commit/push
├── claude_compliance_monitor.py (104 lines)  — SessionStart start / Stop stop / on-demand report: runs the six compliance checks
├── compliance_checks.py      ( 139 lines)  — the six checks of agents/compliance_monitor.md, as code; run_all → JSON report
├── compliance_docs.py        (  81 lines)  — project files, audited docs, history sections stripped
└── tdd_reminder.txt          (  74 lines)  — TDD discipline text injected into subagent prompts

tests/
├── conftest.py                   (  77 lines)  — fixtures: run a hook with stdin JSON + CLAUDE_PROJECT_DIR from a foreign cwd
├── test_parse_config.py          (  88 lines)  — tests for parse_config.py
├── test_claude_commit_gate.py    (  86 lines)  — tests for claude_commit_gate.py
├── test_hook_io.py               (  81 lines)  — tests for hook_io.py
├── test_claude_read_gate.py      (  72 lines)  — tests for claude_read_gate.py
├── test_bash_targets.py          (  40 lines)  — tests for bash_targets.py
├── test_claude_advisory_scan.py  (  82 lines)  — tests for claude_advisory_scan.py
├── test_advisory_dismissals.py   (  29 lines)  — tests for advisory_dismissals.py
├── test_claude_token_monitor.py  (  42 lines)  — tests for claude_token_monitor.py
├── test_claude_subagent_gate.py  (  52 lines)  — tests for claude_subagent_gate.py
├── test_compliance_checks.py     ( 148 lines)  — tests for compliance_checks.py
└── test_claude_compliance_monitor.py ( 63 lines) — tests for claude_compliance_monitor.py
```

Total: see `wc -l hooks/* tests/*.py`. Suite: 97 tests.

---

## Key Decisions & Notes

- **Python fallback** — `parse_config.py` exists as a fallback for when `yq` is unavailable in the shell hook environment. Shell hook tries `yq` first, falls back to this script.
- **CWD dependency** — `parse_config.py` and `pre-commit` open `compliance_config.yaml` relative to CWD; git hooks always run from the repo root. The Claude Code hooks do NOT rely on cwd: they `chdir` to `$CLAUDE_PROJECT_DIR` via `hook_io.enter_project_root`.
- **Hook I/O contract** — Claude Code passes events as JSON on stdin (no `$FILE_PATH`); exit 1 never blocks; exit-0 stderr and Pre/PostToolUse plain stdout never reach the model. Every Claude Code hook speaks JSON on stdout through `hook_io.py`. Tests drive hooks as subprocesses from a foreign cwd so a regression to the old contract fails loudly.
- **List-of-dicts format** — When a YAML list contains dicts, outputs `key=value` pairs separated by `---` sentinel lines. Shell consumers must handle this format.
- **Exit code contract** — Exits 1 on missing key or usage error; exits 0 on success. Shell hooks rely on this to detect missing config keys.

---

## Version Decision Table

| Change type | Version bump |
|---|---|
| Line count correction only | patch |
| New file added to module | minor |
| File removed or renamed | minor |
| Module behavior/API changed | minor |
| Module removed or replaced | major |

---

## Module Change Checklist

Run this checklist after every change to this module. Do not skip items.

- [ ] **Line counts** — Update every file's line count in the Architecture & File Map above (`wc -l` each file)
- [ ] **New files** — If you created a new file: add it to the File Map above, add it to `CONTEXT.md` Architecture & File Map, and ensure it has the Area/PRD/NOTE header
- [ ] **Removed files** — If you deleted a file: remove it from the File Map above and from `CONTEXT.md`
- [ ] **Split files** — If you split a file: update the original's line count, add the new file(s) everywhere, update imports in consumers
- [ ] **Interface changes** — If filenames or output formats changed: update the Interface Contracts table in `CONTEXT.md`
- [ ] **`docs/SCRIPT_PURPOSES.md` updated** — Every new hook gets a Script Registry entry. Hooks are infrastructure, not deliverable content, so a Deliverable → Code Provenance row is usually not needed — note "internal — does not surface in the deliverable" if registering.
- [ ] **Version bump** — Increment this file's version per the Version Decision Table above
- [ ] **Recent Changes** — Add a dated bullet to the Recent Changes section above
