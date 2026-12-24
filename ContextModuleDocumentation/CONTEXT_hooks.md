# ContextModuleDocumentation/CONTEXT_hooks.md

Version: 1.8.0

---

## Module Summary

The `hooks` module (`hooks/`) provides enforcement scripts for git pre-commit gates and Claude Code tool-use hooks. It owns the YAML config parser fallback (`parse_config.py`), the git pre-commit hard gate (`pre-commit`), and the Claude Code read gate and advisory scanner. It does NOT own policy definitions — those live in `compliance_config.yaml`.

---

## Current Module State

**stable** — All hooks implemented with full test coverage; `pre-commit`, `claude_read_gate.py`, and `claude_advisory_scan.py` all created.

---

## Recent Changes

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
├── pre-commit               (287 lines)  — git pre-commit hard gate; enforces headers, line limit, no hardcoded values, TDD, Color check
├── parse_config.py           (72 lines)  — YAML dotted-key resolver; outputs shell-friendly values
├── claude_read_gate.py      (143 lines)  — PreToolUse hook; blocks Edit/Write until CONTEXT file read
├── claude_advisory_scan.py  (148 lines)  — PostToolUse hook; advisory hardcoded pattern scanner
├── claude_subagent_gate.py  (121 lines)  — PreToolUse hook; injects CLAUDE.md compliance into Agent dispatches
├── claude_token_monitor.py  (114 lines)  — PostToolUse hook; warns when critical .md files approach the subagent read ceiling
├── claude_commit_gate.py    (112 lines)  — PreToolUse Bash hook; returns an "ask" decision for git commit/push
└── tdd_reminder.txt          (74 lines)  — TDD discipline text injected into subagent prompts

tests/
├── test_parse_config.py      (88 lines)  — 10 tests for parse_config.py
└── test_claude_commit_gate.py (86 lines) — 16 tests for claude_commit_gate.py
```

Total: 1,245 lines across 10 files.

---

## Key Decisions & Notes

- **Python fallback** — `parse_config.py` exists as a fallback for when `yq` is unavailable in the shell hook environment. Shell hook tries `yq` first, falls back to this script.
- **CWD dependency** — Script opens `compliance_config.yaml` relative to CWD. Must be invoked from project root (which git hooks always do).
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
