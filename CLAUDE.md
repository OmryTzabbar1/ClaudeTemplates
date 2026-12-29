# CLAUDE.md

**IMPORTANT: Read this entire file before making ANY code changes.**

Version: 2.6.0

---

## ⛔ TIER 1 — NON-NEGOTIABLE RULES

These rules are hard constraints. Violations are caught by hooks and block commits.

1. **TDD** — Write the test first. Then write the minimum code to make it pass. No untested code ships. No exceptions. Every source file that contains logic (classes, methods, functions) must have a corresponding test file. Do NOT skip tests for "thin wrappers." Do NOT skip tests because "the underlying class is already tested." Do NOT defer tests to "integration testing later." Do NOT create a source file without creating its test file in the same task. If a file is too simple to test meaningfully, write a trivial test — do not skip it. *Enforced by pre-commit hook.*

2. **150-line file limit** — All source files must stay under 150 lines. If a file exceeds this, refactor or split it before committing. *Enforced by pre-commit hook.*

3. **No hardcoded values** — Never hardcode secrets, credentials, file paths, URLs, API endpoints, model names, numeric thresholds, timeouts, or converter names in source code. Every such value must come from a config file, an environment variable, or a function parameter with a documented default. *Enforced by pre-commit hook.*

4. **File headers** — Every source file must open with an Area/PRD/NOTE header in the language's comment syntax. *Enforced by pre-commit hook.*

   | Language | Syntax |
   |----------|--------|
   | Python, Shell, Ruby, YAML | `# Area: ...` / `# PRD: ...` / `# NOTE: ...` |
   | JS, TS, Go, Rust, Java, C, C# | `// Area: ...` / `// PRD: ...` / `// NOTE: ...` |
   | CSS | `/* Area: ... */` / `/* PRD: ... */` / `/* NOTE: ... */` |
   | HTML | `<!-- Area: ... -->` / `<!-- PRD: ... -->` / `<!-- NOTE: ... -->` |

   Header content:
   - **Area:** `<Module Name>`
   - **PRD:** `plans/<plan-filename>.md`
   - **NOTE:** `After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.`

---

## 📋 TIER 2 — BEFORE STARTING WORK

### Subagent Rules

Every subagent working on this project MUST, in this order:

1. Read this entire CLAUDE.md
2. Read `CONTEXT.md` — includes architecture, terminology, data flow, interface contracts, and the Module Context Files table
3. Read the `ContextModuleDocumentation/CONTEXT_*.md` for the module being worked on
4. Cross-reference dependencies against the Interface Contracts table in CONTEXT.md
5. Output structured read confirmation to the conversation immediately after reading each CONTEXT file, before any Edit or Write tool calls on files in that module:
   `CONTEXT READ: <file> | state: <phase> | last change: <date+desc> | open tasks: <N>`
6. If creating a new module, create its `CONTEXT_*.md` first using the template at `CONTEXT_MODULE.md`
7. Run the Pre-Completion Compliance Checklist (Tier 3) before reporting done
8. Do not report work as complete until all checklist items pass

### Behavioral Expectations

- **Modularity** — Single responsibility per module. If it needs a long explanation, it does too much.
- **Check existing code first** — Search the codebase before implementing. Never duplicate logic.
- **Reuse before writing** — Wire into existing functions and modules. New code is a last resort.
- **Register every new file** — When creating a new source file (including splits/extractions), immediately: add the file header, add it to the module's CONTEXT_*.md and CONTEXT.md file maps with line count, add it to the Interface Contracts table if it produces or consumes files, AND add it to `docs/SCRIPT_PURPOSES.md` under the Script Registry. If the new file or its output surfaces a number, screen, endpoint, or other element in the project's reader-facing deliverable (report, web app, API, library, build), also add a row under Deliverable → Code Provenance in that same file. `SCRIPT_PURPOSES.md` is the durable bridge between what the project ships and the code that produces it; if it doesn't get updated alongside the code, that link decays.

### Project Intake — ask before building

**Before any code is written in a new project, `docs/PROJECT_INTAKE.md` must be filled in.** If its Status line still says *Intake complete: no*, or any Answer cell still says `[ASK]`, the only permitted work is scaffolding, reading, and asking.

Ask the user the open questions in one batch, in plain language, then write the answers into that file and mirror sections 2–3 into `compliance_config.yaml → tdd:`. Do not invent defaults to avoid asking — a wrong test command or a missed acceptance test surfaces at delivery, which is the most expensive moment to find it. Questions already answered in a brief, spec, or email are recorded with their source, not re-asked.

### The TDD Cycle — how work actually proceeds

Tier 1 rule 1 says tests come first. This is what that looks like in practice, every day, in every module.

**One cycle, one commit:**

> write the failing test → run it and **watch it fail** → implement the minimum → run green → **refactor** → commit

- **Watch it fail first.** A test that has never been red proves nothing. If a new test passes on its first run, either the test is wrong or the behaviour already exists — find out which before writing any implementation.
- **Minimum implementation.** Enough to turn this test green, no more. Anticipated cases arrive as their own cycles with their own tests.
- **Never commit a red tree.** Park at green or back the cycle out.
- **Tests arrive with or before implementation, never after.** "I'll add tests once it works" is the failure mode this rule exists to prevent.

**Refactoring is a required step, not an optional one.** Before every commit, look at what the cycle just produced and ask whether it needs cleaning:

- duplication that should be pulled into a shared function or constant
- a function that has grown long enough to be doing more than one thing
- a name that no longer describes what the thing does
- dead imports, unused fixtures, now-redundant tests
- logic sitting in the wrong module

If something needs cleaning, clean it and re-run the tests before committing. **If nothing needs cleaning, that is a perfectly good answer** — say so and commit. The requirement is that the question gets asked every cycle, not that every cycle changes something. Continuous cleaning is what keeps files under the 150-line cap without emergency surgery.

### Quality Gates

Commands come from `compliance_config.yaml → tdd:`, filled in at intake. Never hardcode them into a plan or a script.

| Gate | Source | Bar |
|---|---|---|
| Test suite | `tdd.test_command` | Green before every commit; enforced by the git pre-commit hook |
| Acceptance test | `tdd.acceptance_test` | Passes **unchanged**. This is the test the deliverable is judged on — a graders' sample test, a golden-output comparison, a client-signed scenario. If it fails, nothing ships, whatever else is green |
| Mutation / coverage | `tdd.mutation.command` + `.paths` | No survivors beyond `survivors_allowed`. Applies to the code that produces delivered values, not to thin I/O wrappers |
| Test isolation | intake §2 | Whatever tests must not touch (network, paid APIs, real databases) stays untouched |

An empty command disables its gate for that project. Disabling a gate is a decision that belongs in `CONTEXT.md § Key Project Decisions`, not a silent omission.

### Work Session Rituals

**Session start**

1. Read `CONTEXT.md` and the module's `CONTEXT_*.md`; read `plans/PROJECT_PLAN.md` § 0 — it names the next failing test to write.
2. `git status --short` — commit anything uncommitted, described as what it actually is, so nothing is orphaned.
3. `git switch main`, pull, branch the module off it.
4. Run `tdd.test_command` — confirm a green baseline. **Never start on red.**
5. Mark the module in progress in `docs/PROGRESS.md` and commit. Opening bookend.

**During** — the TDD cycle above, one cycle per commit.

**Session end**

1. Park at green — finish or back out the in-flight cycle.
2. `tdd.test_command` passes; run the mutation gate if the code it covers changed.
3. Update `docs/PROGRESS.md`, the module's `CONTEXT_*.md`, and `plans/PROJECT_PLAN.md` (check off tests, append a session-log entry).
4. Run `python3 hooks/claude_compliance_monitor.py report` and resolve every FAIL (the Stop hook also flags them to the user after every turn).
5. Commit the doc updates. Closing bookend.
6. Merge to `main` only from a green branch; if the project has CI, confirm the pipeline is green before stopping.

### Commits

Commits and pushes require explicit user approval. `hooks/claude_commit_gate.py` (PreToolUse Bash) intercepts them and returns an `ask` decision — **show the staged diff and the proposed commit message, then wait.** Never work around the gate by chaining, aliasing, or renaming commands.

Commit messages are imperative and descriptive: one cycle's worth of change each.

### Session Scope Assessment

Every implementation plan must open with:

- Modules touched: [list]
- Files created/modified: [N]
- Reversible if incomplete: [yes/no — why]
- Estimated completion confidence: [high/medium/low]
- Split recommended: [yes/no]
- Justification: [one sentence]

### TDD in Plans

Do NOT write implementation plans where any task creates a source file without a corresponding test file. Do NOT use "thin wrapper," "trivial delegation," "already tested via X," or "will be integration-tested" as justification for omitting tests from a plan task. Every task that creates a source file must also create or update a test file in the same task. If a file genuinely cannot be tested (e.g., Unity Gizmos rendering with no callable API), the plan must explicitly state "UNTESTABLE: [reason]" — and this must be reviewed and approved before implementation begins.

### Advisory Warning Response

When you see an `⚠ ADVISORY` warning from the post-edit hook, you must either fix the violation or output a DISMISS line before your next tool call:

`DISMISS: <file>:<line> | <matched pattern> | reason: <justification, 20+ chars>`

Then record it, so the scan stops repeating it and the compliance monitor can audit it: `python3 hooks/claude_advisory_scan.py dismiss <file>:<line> "<warning text after →>" "<justification>"`. The dismissal is keyed on the line's text, so it survives later line moves and goes stale (flagged) when the line is removed.

### Recovery

Git is the recovery path for incorrect CONTEXT updates. Use `git log`/`diff`/`blame` to identify drift. The compliance monitor (`hooks/claude_compliance_monitor.py`) writes its last report to `.claude/last_compliance_report.json` after every turn; at session start its failures are shown to you automatically — resolve them before new work.

---

## 📎 TIER 3 — REFERENCE

### CONTEXT File Maintenance

- Update the relevant `CONTEXT_*.md` after every meaningful change to code, config, or docs
- Read the `CONTEXT_*.md` before touching any module *(enforced by Claude Code hook)*
- Module context files are listed in: CONTEXT.md → Module Context Files table
- Full maintenance rules, required sections, and update triggers: see CONTEXT.md § CONTEXT File Maintenance

### Documentation & Versioning

- Every `.md` file has a semantic version
- Version bump rules are in each `CONTEXT_*.md` file's Version Decision Table
- Plans live in `plans/`, one per module, with exact function signatures
- Full versioning rules: see CONTEXT.md § Versioning Rules

### Pre-Completion Compliance Checklist

Before marking any task complete, all of the following must be true.

**Blocking** (caught by git pre-commit — commit will fail):

- [ ] All tests pass (per `compliance_config.yaml → tdd.test_command` / `pre_commit.test_commands`)
- [ ] Every new behaviour arrived via a test that was watched failing first
- [ ] All source files are under 150 lines
- [ ] No hardcoded values introduced
- [ ] Every source file has the Area/PRD/NOTE header

**Advisory** (caught by the compliance monitor — flagged after every turn, shown at session start):

- [ ] Refactor step considered for every cycle this session (cleaned, or explicitly nothing to clean)
- [ ] Acceptance test still passes unchanged; mutation gate run if its paths changed
- [ ] `docs/PROGRESS.md` and `plans/PROJECT_PLAN.md` reflect what actually finished
- [ ] `docs/PROJECT_INTAKE.md` updated if the user answered a previously open question
- [ ] Every new file registered in CONTEXT.md and its module's CONTEXT_*.md with correct line count
- [ ] Every new file registered in `docs/SCRIPT_PURPOSES.md` Script Registry; any new deliverable-surfacing element (figure, screen, endpoint, etc.) also registered under Deliverable → Code Provenance
- [ ] Line counts in docs match `wc -l`
- [ ] Interface Contracts table matches actual filenames in code
- [ ] All `.md` files have semantic versions, incremented if touched
- [ ] Plans synced with code changes
- [ ] `README.md` reflects current reality if any of these changed: project phase/status, tech stack, repo layout, getting-started steps, or module list (README version bumped if edited). Routine intra-module work does NOT require a README touch — see CONTEXT.md § README.md Maintenance for the trigger list.
