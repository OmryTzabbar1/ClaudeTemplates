# [PROJECT] — Multi-Session Plan

Version: 1.0.0

<!--
This is the MULTI-SESSION PLAN template. setup.sh copies it to
`plans/PROJECT_PLAN.md`.

It is the document a cold session reads first to know exactly what to do
next. Section 0 is the most important thing in it: a session that opens
should be able to read section 0 alone and start work in under a minute.

Keep it honest. A plan that says a module is done when its tests are red
is worse than no plan. Per-session detail, when a module is large enough
to need it, goes in a sibling `Session-0N-Plan.md`; when one exists it is
the authoritative detail and the checklist here is its summary.
-->

Created [YYYY-MM-DD].

---

## 0. Start here next session

**Last session ended:** [date] — [what finished, where it was left, is the tree green].

**Current state:** [N] tests passing. [Acceptance test status.] [Mutation/coverage figure.]

**Next up: [module / session N] — [one line on what it is].**

The next failing test to write: **[the literal next unchecked item from section 4]**

Opening commands:

```sh
git status --short
git switch main && git pull
git switch -c [module-branch]
[test command from compliance_config.yaml -> tdd.test_command]    # expect [N] tests, green
```

**Open with a commit** (CLAUDE.md § Work Session Rituals). **Do not skip the
refactor step** before each commit.

---

## 1. Where things stand

- **Repo:** [path] — **Remote:** [url, or "local only"]
- **Built so far:** [modules/components, one line each]
- **Not built yet:** [the honest list]
- **Known-good baseline:** [commit / tag / date, and what "good" was verified by]

---

## 2. Approach

[Two or three sentences: the build order and why it is that order. What is
being de-risked first. What the acceptance test pins down.]

---

## 3. Session roadmap

| Session | Module | Outcome | Status |
|---|---|---|---|
| 1 | [module] | [what exists at the end of it] | [done / next / not started] |
| 2 | [module] | [outcome] | [status] |
| 3 | [module] | [outcome] | [status] |

---

## 4. Module detail and TDD checklists

Each checklist is ordered. Write the next unchecked test, watch it fail,
implement the minimum, refactor, commit.

### [Module 1] — [what it does]

**Design notes**

- [Decision that shapes the tests: a format, a boundary, an edge case that must hold]

**Tests, in order**

1. [ ] [The simplest true statement about the behaviour]
2. [ ] [The next one]
3. [ ] [Edge case — the one most likely to be wrong]

**Done when:** [the observable condition, not "the code is written"]

### [Module 2] — [what it does]

**Tests, in order**

1. [ ] [...]

---

## 5. Session rituals

Defined once in `CLAUDE.md` § Work Session Rituals — open with a commit,
one TDD cycle per commit with a refactor step, close at green with the
docs updated. This section records only the deviations this project needs:

- [Project-specific ritual, or "none — standard rituals apply"]

---

## 6. Delivery tracker

What the project is judged on, and where each line stands. [Replace the
rows with this project's actual acceptance criteria — a rubric, a client
sign-off list, a definition of done.]

| Criterion | Bar | Status |
|---|---|---|
| [Acceptance test] | [passes unchanged] | [status] |
| [Coverage / mutation] | [bar] | [status] |
| [Deliverable completeness] | [bar] | [status] |

---

## 7. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| [What could go wrong] | [what it costs] | [what reduces it, or the trigger to escalate] |

---

## 8. Session log

<!-- Newest first. One entry per session: what was built, what was learned,
     what was left. This is what makes a cold restart cheap. -->

### [YYYY-MM-DD] — Session [N]: [module]

- **Built:** [what]
- **Tests:** [before] → [after]
- **Learned:** [the thing a future session would otherwise rediscover the hard way]
- **Left:** [what was deliberately not done, and why]
