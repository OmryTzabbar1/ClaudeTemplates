# ClaudeTemplates

Version: 3.5.0

A **meta-template** for structuring software projects so that [Claude Code](https://docs.claude.com/en/docs/claude-code) (and its subagents) can work effectively across multiple sessions. It is not a runnable application — it is a reusable scaffold of project rules, documentation conventions, a machine-readable policy file, and three layers of automated enforcement (git pre-commit, Claude Code hooks, and a session-end compliance auditor agent).

Clone this repo, run `setup.sh` from the root of a fresh project, fill in the placeholders, and you get: deterministic project rules, documentation that stays in sync with code, a guaranteed "read before write" discipline for subagents, and a post-session audit that flags documentation drift.

---

## Table of Contents

1. [Why this exists](#why-this-exists)
2. [The four non-negotiable rules](#the-four-non-negotiable-rules)
3. [The three enforcement layers](#the-three-enforcement-layers)
4. [Repository layout](#repository-layout)
5. [File-by-file reference](#file-by-file-reference)
6. [The hooks module in depth](#the-hooks-module-in-depth)
7. [The compliance_config.yaml schema](#the-compliance_configyaml-schema)
8. [CONTEXT file lifecycle](#context-file-lifecycle)
9. [Versioning rules](#versioning-rules)
10. [Getting started — setup.sh walkthrough](#getting-started--setupsh-walkthrough)
11. [Customization points](#customization-points)
12. [Runtime artifacts (`.claude/`)](#runtime-artifacts-claude)
13. [Testing](#testing)
14. [FAQ](#faq)

---

## Why this exists

Long-running LLM-assisted codebases rot in predictable ways:

- The docs describe yesterday's architecture.
- A subagent edits a module without reading its context file and reintroduces a bug the team already solved.
- A file gradually bloats past the point of comprehension.
- Someone pastes an API key "just for testing" and it gets committed.
- A module gets renamed in code but the Interface Contracts table still names the old file.

This template encodes **rules that catch each of those failures at the moment they happen**, not at code review a week later. The rules live in three layers: a git pre-commit hook that hard-blocks commits, a set of Claude Code hooks that warn and block mid-session, and a read-only compliance monitor that audits docs against code at every turn end and session start. Every policy is centralised in one YAML file (`compliance_config.yaml`) so projects can tune thresholds without editing hook code.

---

## The four non-negotiable rules

From `CLAUDE.md` Tier 1. All four are enforced by the git pre-commit hook — commits will fail if any are violated.

1. **TDD.** Every source file with logic has a sibling test file. Write the test first. No "thin-wrapper" exemption, no "integration-test later" deferrals.
2. **150-line file limit.** Source files that exceed 150 lines must be refactored or split before commit. Test files are exempt.
3. **No hardcoded values.** URLs, absolute paths, API keys, IP literals, and inline `password=...` / `api_key=...` assignments are all blocked. Numbers, model names, ports, and timeouts are *advisory*-level warnings (see `compliance_config.yaml` → `advisory.hardcoded_values.warn`).
4. **File headers.** Every source file opens with a three-line `Area: / PRD: / NOTE:` header in the language's comment syntax. The header ties the file to a module and to a plan in `plans/`.

---

## The three enforcement layers

| Layer | What it catches | When it runs | Can it block? |
|---|---|---|---|
| **Git pre-commit** (`hooks/pre-commit`) | Line count > 150, missing Area/PRD/NOTE header, hardcoded URLs/secrets/IPs/home paths, missing test file, failing test suite | On every `git commit` | Yes — hard gate, commit aborts |
| **Claude Code PreToolUse** (`hooks/claude_read_gate.py`, `hooks/claude_subagent_gate.py`, `hooks/claude_commit_gate.py`) | Edit/Write — or a Bash command that writes — on a module file without a read of its CONTEXT file; subagent dispatch without compliance-marker acknowledgement; `git commit` / `git push` without user approval | Before every Edit/Write, every Agent call, and every Bash call | Read gate: yes. Commit gate: asks the user. Subagent gate: no — advisory injection only |
| **Claude Code PostToolUse** (`hooks/claude_advisory_scan.py`, `hooks/claude_token_monitor.py`) | Advisory hardcoded patterns (magic numbers, hardcoded model names, ports, timeouts, retry counts), line count ≥ 90% of limit, `.md` files approaching the 10K-token subagent read ceiling | After every Edit/Write; after Read (for bookkeeping) | No — warnings only; agent must respond with `DISMISS:` lines or fixes |
| **Compliance monitor** (`hooks/claude_compliance_monitor.py`; spec `agents/compliance_monitor.md`) | Unregistered files in CONTEXT maps, line-count mismatches vs `wc -l`, stale file references, missing version bumps on modified `.md` files, under-justified advisory dismissals, broken Interface Contracts rows | Stop (every turn end), SessionStart, on demand (`python3 hooks/claude_compliance_monitor.py report`) | No — writes `.claude/last_compliance_report.json`, tells the user in one line on a FAIL, and shows Claude the last failures at session start |

---

## Repository layout

```
ClaudeTemplates/
├── README.md                          ← this file
├── CLAUDE.md                          project rules, 3-tier; blocking rules + workflow + reference
├── CONTEXT.md                         living project snapshot (architecture, file map, contracts)
├── CONTEXT_MODULE.md                  empty template for per-module CONTEXT_*.md files
├── compliance_config.yaml             machine-readable policy (thresholds, patterns, module map)
├── setup.sh                           bootstrap script — copies templates into a new project safely
├── .gitignore                         this repo's own ignore rules
│
├── hooks/
│   ├── pre-commit                     git pre-commit hard gate (bash)
│   ├── hook_io.py                     shared stdin/JSON I/O for every Claude Code hook
│   ├── parse_config.py                YAML dotted-key resolver — fallback when yq is not installed
│   ├── claude_read_gate.py            PreToolUse: block Edit/Write/Bash writes until module CONTEXT is read
│   ├── bash_targets.py                what a Bash command may write or read (for the read gate)
│   ├── advisory_dismissals.py         dismissal log keyed on line text (scan + monitor)
│   ├── claude_subagent_gate.py        PreToolUse Agent: inject compliance + TDD reminder
│   ├── claude_advisory_scan.py        PostToolUse Edit/Write: advisory pattern scanner
│   ├── claude_token_monitor.py        PostToolUse: warn when .md files approach subagent read limit
│   ├── claude_commit_gate.py          PreToolUse Bash: commit/push returns an "ask" decision
│   └── tdd_reminder.txt               text injected into every subagent prompt by the subagent gate
│
├── agents/
│   └── compliance_monitor.md          read-only auditor agent definition — 6 checks, JSON + text output
│
├── templates/
│   ├── PROJECT_README.md              front-door README template for DOWNSTREAM projects
│   ├── PROJECT_INTAKE.md              blocking intake questionnaire (setup.sh seeds docs/PROJECT_INTAKE.md)
│   ├── PROGRESS.md                    session-facing progress file (setup.sh seeds docs/PROGRESS.md)
│   ├── PROJECT_PLAN.md                multi-session plan + ordered TDD checklists (setup.sh seeds plans/PROJECT_PLAN.md)
│   ├── SCRIPT_PURPOSES.md             empty deliverable-to-code provenance template (setup.sh seeds it as docs/SCRIPT_PURPOSES.md)
│   ├── CONTEXT_MODULE_EXAMPLE.md      worked example of a populated per-module CONTEXT file
│   └── gitignore                      generic .gitignore template (Python + IDE + OS + optional Unity)
│
├── ContextModuleDocumentation/
│   └── CONTEXT_hooks.md               state file for this repo's own `hooks/` module
│
├── ClaudeInstructions/                screenshots / reference images captured during design
├── docs/
│   └── superpowers/
│       └── specs/                     design specifications (created on demand)
├── plans/                             implementation plans, one per module (created on demand)
├── agents/, src/, tests/              conventional source & test trees (src/ is intentionally empty
│                                      in this meta-template; downstream projects populate them)
├── .claude/
│   ├── settings.json                  Claude Code hook configuration (matchers → scripts)
│   ├── session_reads.json             runtime — tracks which CONTEXT files were read this session
│   ├── session_reads.json.lock        runtime — fcntl lock for the above
│   ├── skills/                        plugin-provided skills (auto-populated)
│   └── (last_compliance_report.json)  written by the compliance_monitor agent
└── .pytest_cache/                     runtime — pytest cache
```

---

## File-by-file reference

### Root documents

#### `CLAUDE.md` — project rules (tiered)

The single source of truth for behavioural rules. Read by every Claude Code session on start-up, and by every subagent before any code change. Organised into three tiers:

- **Tier 1 — Non-Negotiable.** The four hard-gated rules (TDD, 150 lines, no hardcoded values, file headers) with the exact comment syntax per language.
- **Tier 2 — Before Starting Work.** The sequence every subagent must follow: read `CLAUDE.md` → `CONTEXT.md` → relevant `CONTEXT_*.md` → emit a `CONTEXT READ:` confirmation line before any Edit/Write. Also defines the "Session Scope Assessment" block every implementation plan must open with, and TDD-in-plans rules.
- **Tier 3 — Reference.** CONTEXT file maintenance rules, versioning rules, and the full Pre-Completion Compliance Checklist (blocking + advisory items).

#### `CONTEXT.md` — living project snapshot

The project's state-of-the-world document. Unlike `CLAUDE.md` (which prescribes behaviour), `CONTEXT.md` describes reality. Sections: Project Summary, Current Project State (phase table), Recent Changes (rolling 10–20 entries), Pending Tasks, Terminology, Architecture, Data Flow, **Module Context Files table** (canonical index — `CLAUDE.md` points here), **Architecture & File Map** (every file with line counts), **Interface Contracts** (every file produced by one module and consumed by another), Versioning Rules, CONTEXT File Maintenance rules, `CONTEXT_FILEMAP.md` extraction convention, `README.md` maintenance triggers, and Key Project Decisions.

#### `CONTEXT_MODULE.md` — empty per-module template

Copied (or adapted) to `ContextModuleDocumentation/CONTEXT_<module>.md` whenever a new module is created. Required sections: Module Summary, Current Module State (`planning | in-progress | stable | deprecated`), Recent Changes, Pending Tasks, Architecture & File Map, Key Decisions & Notes, Version Decision Table, and a **Module Change Checklist** that must be run after every change to that module. A populated worked example lives at `templates/CONTEXT_MODULE_EXAMPLE.md`.

#### `compliance_config.yaml` — machine-readable policy

One file, consumed by every hook. Sections:

- `pre_commit:` — `max_file_lines`, `file_header.patterns` (regex per language), `file_header.extensions` (extension → language mapping), `hardcoded_values.block` (pattern + description + per-pattern file excludes), `hardcoded_values.allowlist` (safe substrings like `localhost`), `test_commands`, `source_dirs`, `test_dirs`, `exclude_dirs`.
- `advisory:` — `hardcoded_values.warn` list of non-blocking pattern/description pairs consumed by `claude_advisory_scan.py`; `dismissal_log` path; `min_justification_length`.
- `read_gate:` — `module_map` (module name → `{source_dir, context_file}`), `confirmation_pattern` (regex for the `CONTEXT READ:` line), `session_state_file`.
- `compliance_monitor:` — `agent_definition` path, `report_path`, list of `checks` with ids and descriptions.

#### `setup.sh` — bootstrapping script

Safe to re-run. It checks prerequisites (Python 3, git repo), copies template files **without overwriting** existing ones (via `copy_if_missing`), copies every hook into `hooks/` and `chmod +x`'s them, copies the compliance monitor agent, copies `templates/PROJECT_README.md` to `README.md` if the project has none, copies `templates/SCRIPT_PURPOSES.md` to `docs/SCRIPT_PURPOSES.md` if the project has none, creates `ContextModuleDocumentation/`, `plans/`, `docs/superpowers/specs/`, `.claude/` directories, installs the git pre-commit hook with **chain/append/skip** options if one already exists, writes `.claude/settings.json` with the correct nested `{matcher, hooks: [{type, command}]}` shape, and seeds `.gitignore` from `templates/gitignore` (adding Claude session-file entries idempotently as a backstop).

#### `.gitignore`

Python build artefacts (`__pycache__/`, `*.pyc`, `.pytest_cache/`, venvs, `*.egg-info/`, `build/`, `dist/`), the four runtime `.claude/` state files (`session_reads.json`, `session_reads.json.lock`, `advisory_dismissals.json`, `last_compliance_report.json`), `.claude/worktrees/`, IDE artefacts (`.vscode/`, `.idea/`, swap files), and OS noise (`.DS_Store`, `Thumbs.db`).

### `hooks/`

See the [dedicated section below](#the-hooks-module-in-depth) for each hook's mechanics.

### `agents/compliance_monitor.md`

A read-only auditor agent definition. Given the session's changed files and the full text of `compliance_config.yaml`, `CONTEXT.md`, every `CONTEXT_*.md`, and `.claude/advisory_dismissals.json`, it runs **six independent checks**:

1. **file_registration** — every source file appears in `CONTEXT.md` and in its module's `CONTEXT_*.md`.
2. **line_count_accuracy** — every documented line count matches `wc -l` exactly (tolerance 0).
3. **interface_contracts** — every row in the Interface Contracts table has files that exist on disk and greps cleanly in both producer and consumer (signal check — dynamic filenames may not match).
4. **version_incremented** — every `.md` file in the git diff has a higher `Version:` than `git show HEAD:<file>`.
5. **removed_files_cleaned** — no CONTEXT file references a path that no longer exists.
6. **advisory_dismissals_reviewed** — every entry in the dismissal log has a `reason` of at least `min_justification_length` characters, records its line's text, and that line still exists in the file.

It writes a JSON report to `.claude/last_compliance_report.json` and prints a human-readable summary. It never modifies files and never suggests fixes.

### `templates/`

#### `templates/PROJECT_README.md`

The front-door README template for **downstream** projects (not this meta-template's own README). `setup.sh` places it as `README.md` in a fresh project via `copy_if_missing`. Sections: pitch, Status table (phases), Tech Stack, Repository Layout, Development Conventions, Getting Started, Versioning. Header comment explains the update triggers (phase changes, tech-stack changes, repo-layout changes, getting-started changes, module additions/removals).

#### `templates/SCRIPT_PURPOSES.md`

Empty template for a project's *deliverable-to-code provenance* file. `setup.sh` copies it to `docs/SCRIPT_PURPOSES.md` in a fresh project. Two views: **Deliverable → Code Provenance** (start with a report section / screen / endpoint, find the producing script) and **Script Registry** (start with a source file, find what it does and what shipped output depends on it). The template is deliberately deliverable-shape-agnostic — works for analysis reports, web apps, public APIs, libraries, or game builds. Maintenance is enforced by `CLAUDE.md` Tier 2 ("Register every new file") and a new bullet in every `CONTEXT_<module>.md` Module Change Checklist. Backported from a stats-pipeline project where the analysis report (DOCX) drifted from the code with no traceback path; this template prevents that loss of provenance for future projects.

#### `templates/CONTEXT_MODULE_EXAMPLE.md`

A populated worked example of a per-module CONTEXT file (fictional "Config" module). Shows realistic Recent Changes entries with line-count deltas, a realistic File Map, real Key Decisions (rejected alternatives and trade-offs), and a checked-off Module Change Checklist. Referenced from the header comment in `CONTEXT_MODULE.md`.

#### `templates/gitignore`

Same baseline as the repo's own `.gitignore` plus a **commented-out Unity section** (`Library/`, `Temp/`, `Logs/`, `*.csproj`, etc.). Downstream Unity projects uncomment it; other projects leave it off. `setup.sh` copies this into a project that has no `.gitignore` yet.

### `ContextModuleDocumentation/CONTEXT_hooks.md`

The live CONTEXT file for this repository's own `hooks/` module. Serves as a real-world example readers can compare against the empty template. Contains the file map for the six hook scripts with current line counts.

### `ClaudeInstructions/`

Three reference screenshots captured during initial design. Not consumed by any tooling — kept for human context.

### `docs/superpowers/specs/`

Design specs live here. Naming convention: `YYYY-MM-DD-<spec-name>.md`. Consumed by humans and referenced from plan documents.

### `plans/`

Implementation plans, one per module. Naming convention: `YYYY-MM-DD-<plan-name>.md`. Each source file's `PRD:` header line points to a plan here. Plans contain exact function signatures (copy-pasted from source, never paraphrased) and a File Mapping table. Created on demand — this meta-template has none yet.

### `src/`, `tests/`

Empty in this meta-template — downstream projects populate them. The template ships one test file (`tests/test_parse_config.py`) because `hooks/parse_config.py` is real logic in this repo and the TDD rule applies to this repo too (10 tests covering scalar values, list values, dict values, missing keys, and usage errors).

---

## The hooks module in depth

**The Claude Code hook contract** (code.claude.com/docs/en/hooks), which every hook follows through `hooks/hook_io.py`: the event arrives as **JSON on stdin** — there is no `$FILE_PATH` variable, the path is `tool_input.file_path`. `$CLAUDE_PROJECT_DIR` names the project root; the process cwd is the agent's and can drift, so hooks `chdir` to the root before reading `compliance_config.yaml`. Claude never sees stderr from an exit-0 hook, nor plain stdout from Pre/PostToolUse, and **exit 1 does not block**. So: blocks are `permissionDecision: "deny"` JSON, advisories are PostToolUse `additionalContext` JSON, and the subagent reminder is an `updatedInput` rewrite of the subagent prompt. All hooks read `compliance_config.yaml` for their thresholds and patterns — **no hook hardcodes policy**. (Before v3.3.0 four hooks were silent no-ops because of `$FILE_PATH`; see `docs/superpowers/plans/2026-12-23-hook-stdin-io.md`.)

### `hooks/hook_io.py` (109 lines)

Shared I/O for the Claude Code hooks: `read_event`, `tool_file_path`, `project_root`, `enter_project_root`, `relative_to_root`, `path_from`, `load_config`, `emit_context`, `emit_deny`, `emit_updated_input`. Tested by `tests/test_hook_io.py`.

### `hooks/pre-commit` (285 lines, bash)

The git pre-commit hard gate. Flow:

1. Loads `MAX_LINES`, `SOURCE_DIRS`, `EXCLUDE_DIRS`, and `TEST_CMDS` from `compliance_config.yaml` via `yq` (preferred) or `hooks/parse_config.py` (fallback).
2. Enumerates staged files via `git diff --cached --name-only --diff-filter=ACM` and filters to source files (under a `source_dirs` prefix, not under an `exclude_dirs` prefix).
3. For each source file: checks line count, checks language-specific Area/PRD/NOTE header (Python/shell `#`; JS/TS/Go/Rust/Java/C# `//`; CSS `/* */`; HTML `<!-- -->`), checks hardcoded-value patterns (URL literals with allowlist for `localhost`/`127.0.0.1`/`example.com`, `sk-<20+ alnum>` API keys, `/Users/…` or `/home/…` paths, IP literals, inline `api_key=` / `password=` assignments, and `new Color(...)` in C# non-config files).
4. Runs TDD check: every staged `.cs` under `Assets/` needs a sibling `<Name>Tests.cs` in `Assets/Tests/EditMode|PlayMode` or `tests/`; every staged `.py` with `def` or `class` needs a sibling `tests/test_<name>.py`.
5. Runs every command in `pre_commit.test_commands`.
6. Exits 1 with a `BLOCKED:` summary if any failures; exits 0 with `ALL CHECKS PASSED` otherwise.

### `hooks/parse_config.py` (72 lines)

A minimal YAML resolver used when `yq` is absent. Takes a dotted key path (`pre_commit.max_file_lines`) and prints the resolved value. Lists print one item per line; lists of dicts print `key=value` pairs separated by a `---` sentinel; dicts print `key=value` pairs; missing keys exit 1. Tested by `tests/test_parse_config.py` (10 tests).

### `hooks/claude_read_gate.py` (142 lines)

The **read gate** — Claude Code `PreToolUse` and `PostToolUse` hooks. Four sub-commands:

- `record` — bound to `PostToolUse Read`; stamps the project-relative path into `.claude/session_reads.json` under an `fcntl` exclusive lock so concurrent hook invocations don't corrupt the file.
- `check` — bound to `PreToolUse Edit|Write|NotebookEdit`; takes the path from the stdin event, makes it project-relative, looks up its module via `read_gate.module_map`, and if the module's `context_file` has not been read **in this session** (keyed by the event's `session_id`; a 4-hour window is the fallback), returns a `deny` decision with a `⛔ READ GATE:` reason. Tested by `tests/test_claude_read_gate.py`.
- `check-bash` / `record-bash` — the same rule for the shell, bound to `PreToolUse Bash` / `PostToolUse Bash`. `hooks/bash_targets.py` decides what a command touches: if it mentions a gated path and contains any write marker (redirect, `sed -i`, `tee`, `cp`/`mv`/`rm`, `git mv/rm/checkout/restore`, Python `open(..., "w")` or `.write(`), every gated path it mentions counts as written; a `cat`/`sed -n`/`head`/`tail` of a CONTEXT file counts as reading it. Deliberately conservative — a false alarm costs one CONTEXT read. Tested by `tests/test_bash_targets.py`.

This is the mechanism that forces subagents to actually read a module's CONTEXT file before touching it, and to emit the `CONTEXT READ: <file> | state: … | last change: … | open tasks: N` confirmation line.

### `hooks/claude_subagent_gate.py` (132 lines)

A `PreToolUse Agent` hook that never blocks. Reads `tool_input.prompt` from the stdin event. If the prompt already contains any of `CLAUDE.md`, `CONTEXT READ:`, `Pre-Completion Compliance`, or `MANDATORY FIRST STEPS`, or the subagent type is read-only (`subagent_gate.skip_subagent_types`, default Explore/Plan/claude-code-guide/web-fetch/statusline-setup), it stays silent. Otherwise it returns `updatedInput` with the "MANDATORY SUBAGENT COMPLIANCE" block plus `hooks/tdd_reminder.txt` appended to the subagent's prompt (with `permissionDecision: "allow"`, which `updatedInput` requires; deny/ask rules still apply). Tested by `tests/test_claude_subagent_gate.py`.

### `hooks/claude_advisory_scan.py` (117 lines)

A `PostToolUse Edit|Write` hook with two sub-commands:

- `scan` — takes the path from the stdin event and scans the file against `advisory.hardcoded_values.warn` regexes (magic-number assignments, `timeout=`, hardcoded model names, `port=`, `sleep(n)`, `max_retries=`) and returns `⚠ ADVISORY:` lines with file:line:match as PostToolUse `additionalContext` (skipping lines already dismissed), plus `⚠ LINE COUNT:` when the file reaches 90 % of `max_file_lines`. Exits 0 — warnings, not gates. Tested by `tests/test_claude_advisory_scan.py`.
- `dismiss <file:line> <pattern> <reason>` — validates the reason length against `advisory.min_justification_length` and appends an entry to `advisory.dismissal_log` (`.claude/advisory_dismissals.json`) with the line's text and an ISO-8601 timestamp (`hooks/advisory_dismissals.py`). The dismissal is keyed on that text, not the line number, so it holds wherever later edits move the line, and the compliance monitor flags it once the line is gone. This is the formal record of "I saw the warning, here's why I'm keeping the code" — the compliance monitor later audits these dismissals for adequate justification.

### `hooks/claude_token_monitor.py` (112 lines)

A `PostToolUse` hook that watches exactly four file patterns: `CLAUDE.md`, `CONTEXT.md`, `CONTEXT_FILEMAP.md`, and any `ContextModuleDocumentation/CONTEXT_*`. Estimates token count as `words × 1.5`. If the file is over 8 000 tokens it returns a `TOKEN WARNING` as `additionalContext`; over 10 000, `TOKEN LIMIT` urging extraction to a sibling file (the standard escape valve is the `CONTEXT_FILEMAP.md` extraction pattern documented in `CONTEXT.md`). Thresholds come from `compliance_config.yaml → token_monitor.{hard_limit, warning_threshold, tokens_per_word}` if present, with the documented fallbacks.

### `hooks/claude_commit_gate.py` (112 lines)

A `PreToolUse Bash` hook. Reads the hook event from stdin and matches the command against `commit_gate.patterns` in `compliance_config.yaml` (default: any `git … commit|push`, including chained and `-C`-prefixed forms). On a match it prints a `permissionDecision: "ask"` block with `commit_gate.reason`, so Claude Code stops and the user sees the staged diff and the proposed message before history is written. Everything else — `git status`, `git diff`, test commands — passes silently. A malformed event or a missing config never stalls the session: the gate falls back to documented defaults and always exits 0. Tested by `tests/test_claude_commit_gate.py` (16 tests).

### `hooks/tdd_reminder.txt` (non-executable)

The full TDD discipline text appended to every subagent prompt that lacks compliance markers. Specifies the Red-Green-Refactor cycle, the branch workflow for plan tasks (test-only commit first, implementation commit second), rationalizations that are not acceptable, and the self-check before reporting done.

### `.claude/settings.json`

Wires each hook to its Claude Code event:

| Event | Matcher | Command |
|---|---|---|
| `PreToolUse` | `Edit\|Write\|NotebookEdit` | `python3 "$CLAUDE_PROJECT_DIR"/hooks/claude_read_gate.py check` |
| `PreToolUse` | `Agent` | `python3 "$CLAUDE_PROJECT_DIR"/hooks/claude_subagent_gate.py` |
| `PreToolUse` | `Bash` | `python3 "$CLAUDE_PROJECT_DIR"/hooks/claude_commit_gate.py`, then `claude_read_gate.py check-bash` |
| `PostToolUse` | `Bash` | `python3 "$CLAUDE_PROJECT_DIR"/hooks/claude_read_gate.py record-bash` |
| `PostToolUse` | `Read` | `python3 "$CLAUDE_PROJECT_DIR"/hooks/claude_read_gate.py record` |
| `PostToolUse` | `Edit\|Write\|NotebookEdit` | `python3 "$CLAUDE_PROJECT_DIR"/hooks/claude_advisory_scan.py scan` |
| `PostToolUse` | `Edit\|Write\|NotebookEdit` | `python3 "$CLAUDE_PROJECT_DIR"/hooks/claude_token_monitor.py` |

---

## The `compliance_config.yaml` schema

```yaml
version: "1.0.0"

pre_commit:
  max_file_lines: 150                  # Tier 1 rule #2
  file_header:
    required: true
    patterns:                          # Regex per language — must appear in first 3 lines
      python:    "^# Area: .+\n# PRD: .+\n# NOTE: .+"
      shell:     "^# Area: .+\n# PRD: .+\n# NOTE: .+"
      js/ts/go/rust/java/csharp: "^// Area: …"
      css:       "^/* Area: …"
      html:      "^<!-- Area: …"
    extensions:
      python:  [".py"]
      shell:   [".sh", ".bash", ".zsh"]
      …
  hardcoded_values:
    block:                             # Patterns that hard-fail the commit
      - pattern, description, [exclude_files]
    allowlist:                         # Substrings that exempt a match (localhost, 127.0.0.1, example.com)
      - pattern, reason
  test_commands: ["pytest tests/"]     # Run at the end of the pre-commit hook
  source_dirs:  ["src/"]
  test_dirs:    ["tests/"]
  exclude_dirs: [".git", "__pycache__", "node_modules", ".venv", "venv"]

advisory:
  hardcoded_values:
    warn:                              # Non-blocking patterns — claude_advisory_scan surfaces them
      - pattern, description
  dismissal_log: ".claude/advisory_dismissals.json"
  min_justification_length: 20         # Character minimum for a DISMISS line

read_gate:
  module_map:                          # Populate as modules are created
    <module>:
      source_dir:  "src/<module>/"
      context_file: "ContextModuleDocumentation/CONTEXT_<module>.md"
  confirmation_pattern: "^CONTEXT READ: .+ \| state: .+ \| last change: .+ \| open tasks: \d+"
  session_state_file: ".claude/session_reads.json"

compliance_monitor:
  agent_definition: "agents/compliance_monitor.md"
  report_path:      ".claude/last_compliance_report.json"
  checks:
    - id, description                  # 6 checks, see agents/compliance_monitor.md

# Optional — consumed by hooks/claude_token_monitor.py if present, with hardcoded fallbacks otherwise
token_monitor:
  hard_limit:         10000
  warning_threshold:   8000
  tokens_per_word:        1.5
```

---

## CONTEXT file lifecycle

```
┌─────────────────┐       creates / bumps       ┌──────────────────────────┐
│  Source change  │ ───────────────────────────▶│ ContextModuleDocumen-    │
│  in src/<mod>/  │                              │ tation/CONTEXT_<mod>.md  │
└─────────────────┘                              │ • File map line counts    │
        │                                        │ • Recent Changes entry    │
        │                                        │ • Version bump            │
        │                                        └──────────────────────────┘
        │                                                  │
        │                                                  ▼
        │                                    ┌──────────────────────────┐
        └───────────────────────────────────▶│ CONTEXT.md (project-     │
                                              │ wide snapshot)           │
                                              │ • File map                │
                                              │ • Interface Contracts     │
                                              │ • Module Context table    │
                                              └──────────────────────────┘
                                                              │
                                                              ▼
                                                ┌─────────────────────┐
                                                │ README.md (only if  │
                                                │ phase/stack/layout/ │
                                                │ getting-started/    │
                                                │ module-list change) │
                                                └─────────────────────┘
```

**Rules (from `CLAUDE.md` Tier 2–3 and `CONTEXT.md`):**

- Read the relevant `CONTEXT_<module>.md` *before* editing any file in that module. Enforced by `claude_read_gate.py`.
- After editing: update the module's File Map (line counts via `wc -l`), add a dated Recent Changes entry, bump the module's semantic version per its Version Decision Table, and update `CONTEXT.md` if the change added/removed/renamed a file or changed an Interface Contracts row.
- Update `README.md` only on these triggers: project phase change, tech-stack change, repo-layout change, getting-started change, or a module added/removed. Routine intra-module work does **not** touch `README.md`.

---

## Versioning rules

Every `.md` file carries a `Version: X.Y.Z` line near the top. Default bump rules (from `CONTEXT_MODULE.md`'s Version Decision Table):

| Change type | Bump |
|---|---|
| Line-count correction only | patch |
| New file added to module | minor |
| File removed or renamed | minor |
| Module behaviour/API changed | minor |
| Module removed or replaced | major |

Projects can override globally by adding a `## Version Decision Table Override` section to `CONTEXT.md § Versioning Rules`. The compliance monitor's `version_incremented` check fails any modified `.md` file whose version was not bumped vs. `git show HEAD:<file>`.

---

## Getting started — `setup.sh` walkthrough

From the root of a fresh project (must be a git repo — `git init` first):

```bash
/path/to/ClaudeTemplates/setup.sh
```

Step by step:

1. **Prerequisites** — verifies `python3` is on PATH and the current directory is a git repo. Warns (does not fail) if `yq` is missing.
2. **Copy template files** — `copy_if_missing` for `CLAUDE.md`, `CONTEXT.md`, `CONTEXT_MODULE.md`, `compliance_config.yaml`. Existing files are preserved.
3. **Copy hooks** — every file in `hooks/` (including `tdd_reminder.txt`) is copied and the scripts are `chmod +x`'d.
4. **Copy the compliance monitor spec** — `agents/compliance_monitor.md` (the checks themselves run from `hooks/claude_compliance_monitor.py`, copied in step 3).
5. **Seed `README.md`** — if the project has none, copies `templates/PROJECT_README.md` (this is the downstream front-door README, not this meta-template's README).
6. **Create directories** — `ContextModuleDocumentation/`, `plans/`, `docs/superpowers/specs/`, `.claude/`.
7. **Seed the working docs** — `docs/PROJECT_INTAKE.md` (the blocking intake questionnaire), `docs/PROGRESS.md`, and `plans/PROJECT_PLAN.md`, each only if absent.
8. **Seed `docs/SCRIPT_PURPOSES.md`** — if the project has none, copies `templates/SCRIPT_PURPOSES.md`. This is the deliverable-to-code provenance file referenced by `CLAUDE.md` and every `CONTEXT_<module>.md` Module Change Checklist.
8. **Install the git pre-commit hook** — if `.git/hooks/pre-commit` already exists, prompts with three options: **(1)** chain (rename existing to `pre-commit.local`, call it before the template hook), **(2)** append (add an `exec` line to the existing hook), or **(3)** skip (print manual instructions).
9. **Write `.claude/settings.json`** — writes the full hook configuration if the file is absent; if present, warns and prints the merge-in block for the user to add manually.
10. **Update `.gitignore`** — seeds from `templates/gitignore` if absent; then idempotently appends the three Claude session-state paths (`session_reads.json`, `advisory_dismissals.json`, `last_compliance_report.json`) as a backstop.
11. **Summary** — prints a "Next steps" checklist: fill in README, CLAUDE.md, CONTEXT.md, and `docs/SCRIPT_PURPOSES.md` placeholders, add module entries to `compliance_config.yaml → read_gate.module_map`, then start your first Claude Code session.

The script is idempotent — safe to re-run after updating the template.

---

## Customization points

| What to change | Where |
|---|---|
| Line limit | `compliance_config.yaml → pre_commit.max_file_lines` |
| Test commands run by pre-commit | `pre_commit.test_commands` |
| Header regex / comment style | `pre_commit.file_header.patterns` and `pre_commit.file_header.extensions` |
| Source directories scanned | `pre_commit.source_dirs` |
| Hardcoded-value block patterns | `pre_commit.hardcoded_values.block` (add/remove entries) |
| Allowlisted substrings | `pre_commit.hardcoded_values.allowlist` |
| Advisory-level patterns | `advisory.hardcoded_values.warn` |
| Module → CONTEXT file mapping | `read_gate.module_map` (add an entry per module) |
| Token warning thresholds | `token_monitor.{hard_limit, warning_threshold, tokens_per_word}` |
| Advisory dismissal minimum length | `advisory.min_justification_length` |
| Session timeout for read gate | constant `SESSION_TIMEOUT_SECONDS` in `hooks/claude_read_gate.py` (default 4 h) |
| Compliance monitor checks | `compliance_monitor.checks` list + edit `agents/compliance_monitor.md` |

Language support can be extended by adding an `extensions` and `patterns` entry in `pre_commit.file_header` plus a case in `hooks/pre-commit`'s `get_language()` and `check_header()` functions.

---

## Runtime artifacts (`.claude/`)

These are machine-local, git-ignored, and recreated on demand:

| File | Written by | Purpose |
|---|---|---|
| `.claude/settings.json` | `setup.sh` / human | Hook wiring — **this one is tracked in git** |
| `.claude/session_reads.json` | `claude_read_gate.py record` | `{"timestamp": …, "reads": {path: ts}}` — source of truth for "was CONTEXT read" |
| `.claude/session_reads.json.lock` | `claude_read_gate.py` | `fcntl` lock file; empty |
| `.claude/advisory_dismissals.json` | `claude_advisory_scan.py dismiss` | Append-only log of `{file, line, pattern, reason, timestamp}` entries |
| `.claude/last_compliance_report.json` | `hooks/claude_compliance_monitor.py` (Stop, `report`) | Most recent audit output — check at session start if prior session ended with FAILs |

---

## Testing

This meta-template contains one test file — `tests/test_parse_config.py` (10 tests) — because `hooks/parse_config.py` is real logic and the TDD rule applies recursively. Run with:

```bash
pytest tests/
```

The test suite verifies scalar resolution (integers, booleans, strings), list-of-strings and list-of-dicts output, dict output, missing-key exit codes, and usage errors. `hooks/pre-commit` invokes this same command on every commit.

---

## FAQ

**Q: Do I have to use all three enforcement layers?**
A: No. The pre-commit hook is the most valuable — it's a hard gate. The Claude Code hooks only run inside Claude Code sessions. The compliance monitor runs from the SessionStart and Stop hooks, and on demand. You can drop any layer by deleting its files (or its entry in `.claude/settings.json`).

**Q: What if a file genuinely cannot be unit-tested?**
A: The plan document must say `UNTESTABLE: <reason>` explicitly, and this must be reviewed before implementation. The pre-commit TDD check can be bypassed *only* by a formally approved exception, never by `--no-verify`.

**Q: How do I dismiss a false-positive advisory warning?**
A: Output a line of the form `DISMISS: <file>:<line> | <matched pattern> | reason: <≥ 20 chars>` before your next tool call, or invoke the hook directly: `python3 hooks/claude_advisory_scan.py dismiss <file:line> <pattern> <reason>`. The compliance monitor later audits that every dismissal has a long-enough reason.

**Q: My pre-commit hook already exists — will `setup.sh` clobber it?**
A: No. Setup detects an existing hook and prompts for chain / append / skip.

**Q: When should I extract the Architecture & File Map out of `CONTEXT.md`?**
A: When it grows past ~200 lines or when subagents start reading `CONTEXT.md` just to find a file. Move it to a sibling `CONTEXT_FILEMAP.md` with its own version, replace it with a one-line pointer + aggregate source-file count. Full recipe lives in `CONTEXT.md § CONTEXT_FILEMAP.md Extraction`.

**Q: Is this Unity-specific?**
A: No. The default config covers Python, shell, JS/TS, Go, Rust, Java, C#, CSS, and HTML. The `pre-commit` TDD check currently has bespoke blocks for `.cs` (Unity `Assets/Tests/EditMode|PlayMode`) and `.py` (pytest `tests/test_<name>.py`). Add more language blocks as needed.
