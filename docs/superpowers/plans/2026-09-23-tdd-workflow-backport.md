# TDD Workflow Backport — Implementation Plan

Version: 1.0.0

Date: 2026-09-23

---

## Session Scope Assessment

- Modules touched: Hooks, Templates, root docs
- Files created/modified: 5 created, 7 modified
- Reversible if incomplete: yes — additive; existing hooks and rules are untouched
- Estimated completion confidence: high
- Split recommended: no
- Justification: one coherent backport of a working discipline already proven in a downstream project.

---

## Why

The template already *states* TDD as Tier 1 rule 1, but it never said what a TDD day looks like: when a test is watched failing, when refactoring happens, what a session opens and closes with, who approves a commit, and which gates decide whether the deliverable ships. A downstream coursework project (`SE201-Coursework`) evolved that discipline in practice — one cycle per commit, a mandatory refactor step, session bookends, a graded sample test that must pass unchanged, mutation coverage, and a Bash hook that stops commits for approval. Downstream projects rediscovering it one at a time is the waste this backport removes.

The second half of the problem: a fresh project cannot infer its own test command, acceptance test, or mutation bar. Previously Claude would guess. Now it asks — `docs/PROJECT_INTAKE.md` is a blocking gate, and its answers are mirrored into `compliance_config.yaml → tdd:` so every hook, plan, and subagent reads one source of truth.

---

## File Mapping

| File | Change |
|---|---|
| `hooks/claude_commit_gate.py` (112 lines) | **New.** PreToolUse Bash hook; returns an `ask` decision for commit/push. Patterns and reason from `commit_gate:` in config, with documented fallbacks |
| `tests/test_claude_commit_gate.py` (86 lines) | **New.** 16 tests: gated commands, silent pass-through, chained commits, reason content, malformed event, missing config |
| `templates/PROJECT_INTAKE.md` | **New.** Blocking intake questionnaire — deliverable, verification, pacing, constraints |
| `templates/PROGRESS.md` | **New.** Session-facing progress file seeded to `docs/PROGRESS.md` |
| `templates/PROJECT_PLAN.md` | **New.** Multi-session plan: § 0 "start here", roadmap, ordered TDD checklists, delivery tracker, risks, session log |
| `compliance_config.yaml` | Added `commit_gate:` (patterns, reason) and `tdd:` (test_command, acceptance_test, mutation, session rituals) |
| `CLAUDE.md` (v2.3.0 → v2.4.0) | Added Tier 2 sections: Project Intake, The TDD Cycle, Quality Gates, Work Session Rituals, Commits; added Tier 3 checklist items |
| `setup.sh` | Copies the new hook and the three new templates; adds the Bash matcher to the generated `.claude/settings.json`; intake is now step 1 of Next steps |
| `.claude/settings.json` | Bash matcher wired for this repo itself |
| `CONTEXT.md`, `README.md`, `ContextModuleDocumentation/CONTEXT_hooks.md`, `templates/PROJECT_README.md` | Registration, file maps, hook table, conventions |

---

## Function Signatures — `hooks/claude_commit_gate.py`

```python
def load_gate_config():
    """Return (patterns, reason) from compliance_config.yaml, or the defaults."""

def read_command():
    """Extract the Bash command from the hook event on stdin."""

def needs_approval(command, patterns):
    """True when the command matches any gated pattern."""

def ask(reason):
    """Emit the PreToolUse 'ask' decision Claude Code understands."""

def main():
```

---

## Test Plan

`tests/test_claude_commit_gate.py`, written and watched failing before the hook existed (16 failed → 26 passed across the suite):

1. `git commit` / `git push`, including `-C`, env-prefixed, and `--amend` forms → `ask`
2. `git status`, `git diff`, `git log`, `git add`, `pytest`, and an `echo` containing the word "commit" → silent
3. A commit chained behind `&&` → `ask`
4. The reason text names the diff and is long enough to be actionable
5. A malformed event exits 0 and says nothing — a broken event never stalls a session
6. With no `compliance_config.yaml` in cwd, the documented fallback patterns still gate

---

## Verification

- `pytest tests/` — 26 passed
- `bash -n setup.sh` — clean
- `python3 hooks/parse_config.py commit_gate.patterns` and `tdd.test_command` resolve
- Hook line count 112 < 150; Area/PRD/NOTE header present

---

## Notes

- The gate name is literal: it gates, unlike `claude_subagent_gate.py`, which only injects reminders.
- A project with no acceptance test sets `tdd.acceptance_test: ""`. Disabling a gate is a decision that belongs in `CONTEXT.md § Key Project Decisions`, not a silent omission.
- CI is deliberately out of scope here: the template does not assume a remote. `CLAUDE.md § Work Session Rituals` says "if the project has CI, confirm the pipeline is green", which holds whether or not one exists.
