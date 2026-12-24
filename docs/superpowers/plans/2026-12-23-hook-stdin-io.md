# Hook stdin I/O fix

Version: 1.0.0

Created 2026-12-23. Found while scaffolding a downstream project (NBA data collection).

## Session Scope Assessment

- Modules touched: hooks
- Files created/modified: 14 (1 new hook helper, 4 hooks, settings, setup.sh, config, 6 tests, docs)
- Reversible if incomplete: yes — pre-fix files snapshotted; branch `fix/hook-stdin-io`
- Estimated completion confidence: high
- Split recommended: no
- Justification: one root cause (wrong hook I/O contract) shared by four hooks.

## Problem

Four of the six Claude Code hooks were silent no-ops. Evidence: this repo's own
`.claude/session_reads.json` held exactly one recorded read, keyed `""`.

| Defect | Effect |
|---|---|
| `settings.json` passed `"$FILE_PATH"` — Claude Code sets no such variable; the event is JSON on stdin | read gate, advisory scan and token monitor always received an empty path |
| Read gate blocked with `exit 1` + stdout | exit 1 is a non-blocking error in Claude Code; only exit 2 or a `deny` decision blocks |
| Advisory scan / token monitor printed plain stdout on exit 0 | PostToolUse plain stdout never reaches the model |
| Subagent gate printed its reminder to stderr on exit 0 | "Claude never sees stderr from a hook that exits 0" |
| Read gate compared absolute tool paths to relative `module_map` dirs | would have blocked forever once paths arrived |
| Hooks resolved `compliance_config.yaml` against the process cwd | the agent's cwd drifts; hooks silently ran with no config |
| Stale `PRD:` headers pointing at TowerDefense plans | broken provenance |

Contract reference: code.claude.com/docs/en/hooks (verified 2026-12-23).

## Fix

- New `hooks/hook_io.py`: `read_event`, `tool_file_path`, `project_root`
  (`$CLAUDE_PROJECT_DIR`), `enter_project_root`, `relative_to_root`, `path_from`,
  `load_config`, `emit_context`, `emit_deny`, `emit_updated_input`.
- Read gate: path from stdin, stored project-relative, reads keyed by `session_id`
  (4 h window only as fallback), blocks via `permissionDecision: "deny"`.
- Advisory scan / token monitor: path from stdin, output as PostToolUse
  `additionalContext`. Token monitor messages use the configured limit.
- Subagent gate: appends the reminder to the subagent's own prompt via
  `updatedInput` (+ `"allow"`, required for updatedInput to apply). Skips
  read-only subagent types (`subagent_gate.skip_subagent_types`).
- `settings.json` / `setup.sh`: `python3 "$CLAUDE_PROJECT_DIR"/hooks/<hook>.py <action>`,
  no path argument; matchers include `NotebookEdit`; `setup.sh` copies `hook_io.py`.

## File Mapping

| File | Change |
|---|---|
| `hooks/hook_io.py` | new |
| `hooks/claude_read_gate.py` | rewritten I/O + session keying |
| `hooks/claude_advisory_scan.py` | stdin + additionalContext; main split into run_scan/run_dismiss |
| `hooks/claude_token_monitor.py` | stdin + additionalContext; limits loaded after chdir |
| `hooks/claude_subagent_gate.py` | updatedInput injection; skip list |
| `hooks/parse_config.py` | PRD header only |
| `.claude/settings.json`, `setup.sh` | new command strings |
| `compliance_config.yaml` | `subagent_gate:` block |
| `tests/conftest.py`, `tests/test_hook_io.py`, `tests/test_claude_{read_gate,advisory_scan,token_monitor,subagent_gate}.py` | new — 38 tests; suite 26 → 71 |

## Tests, in order (all watched failing first: 15 failed + 1 collection error)

1. [x] hook_io parses stdin / tolerates garbage / extracts paths / relativizes / emits JSON shapes
2. [x] read gate denies before CONTEXT read, unlocks after an absolute-path Read, is session-scoped
3. [x] advisory findings and line-count warnings arrive as additionalContext
4. [x] token monitor warnings arrive as additionalContext and quote the configured limit
5. [x] subagent reminder lands in `updatedInput.prompt`, other fields preserved, read-only types skipped
6. [x] advisory scan is scoped like the pre-commit gate (`source_dirs` minus `exclude_dirs`) — found live
   in the downstream project once the hook finally fired: it flagged `CLAUDE.md` (219 lines) against
   the 150-line *source* cap. New `hook_io.is_source_file`.

## Not done

- `pre-commit` still word-splits staged paths with spaces (harmless today: paths
  outside `source_dirs` are skipped) and fails when pytest collects no tests (exit 5).
- `claude_commit_gate.py` keeps its own config loader; it already read stdin correctly.
