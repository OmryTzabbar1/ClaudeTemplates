# PROJECT_INTAKE.md

Version: 1.0.0

<!--
This is the INTAKE QUESTIONNAIRE. setup.sh copies it to `docs/PROJECT_INTAKE.md`.

Claude: this file is a BLOCKING gate. If the Answer column below is still
empty or still says [ASK], you do not yet know how to build this project.
Ask the user these questions — in one batch, in plain language — and write
their answers here BEFORE writing any code. Then mirror the answers into
`compliance_config.yaml -> tdd:` so hooks, plans, and subagents read one
source of truth.

Do not guess defaults to avoid asking. A wrong test command or a missed
acceptance test is discovered at delivery, which is the most expensive
moment to discover it. Asking costs one message.

Questions the user has already answered elsewhere (in the brief, the spec,
an email thread) do not need re-asking — record the answer and its source.
-->

---

## Status

**Intake complete: [no / yes — date]**

Until this says yes, the only work permitted is scaffolding, reading, and
asking. No source files, no tests, no scraping, no builds.

---

## 1. What is being built and for whom

| Question | Answer |
|---|---|
| What does this project produce? (the deliverable — report, app, API, library, dataset, game build) | [ASK] |
| Who reads or runs it, and what do they do with it? | [ASK] |
| Where does the finished thing live? (path, URL, repo) | [ASK] |
| What does "done" look like? | [ASK] |
| Is there a deadline or a delivery date? | [ASK] |

## 2. How it gets verified

| Question | Answer |
|---|---|
| Language and version? | [ASK] |
| Test runner, and the exact command to run the whole suite? | [ASK] |
| Is there an **acceptance test** — a sample test, golden output, or scenario that defines pass/fail for the whole deliverable? Where does it come from? | [ASK] |
| Is a mutation or coverage gate wanted? Which tool, which paths, what bar? | [ASK] |
| Anything tests must NOT do? (touch the network, hit a paid API, write to a real database) | [ASK] |
| Is there CI? What must be green before a merge? | [ASK] |

## 3. How the work is paced

| Question | Answer |
|---|---|
| One long build, or multiple work sessions? | [ASK] |
| Should each session open and close with a commit? (default: yes) | [ASK] |
| Who approves commits and pushes? (default: the user, via the commit gate hook) | [ASK] |
| Branch per module, or straight to main? | [ASK] |
| Any commit-message or attribution conventions? Anything that must NOT appear in commits or docs? | [ASK] |

## 4. Constraints that change the design

| Question | Answer |
|---|---|
| Credentials, API keys, or contact details the project needs? (never hardcoded — config or env) | [ASK] |
| Rate limits, quotas, or terms of service that bound the work? | [ASK] |
| Data that must not leave the machine? | [ASK] |
| Existing code, data, or a pilot run to match or reuse? | [ASK] |
| Decisions already made that are not up for debate? | [ASK] |

---

## Answers that are still open

<!-- Anything the user deferred. Each entry names what is blocked by it. -->

- [Question] — blocks: [what cannot start until this is answered]

---

## Mirror into config

Once section 2 and 3 are answered, fill `compliance_config.yaml -> tdd:`:

```yaml
tdd:
  test_command: "<from 2>"
  acceptance_test: "<from 2, or empty string>"
  mutation:
    command: "<from 2, or empty string to disable>"
    paths: ["<from 2>"]
  session:
    open_with_commit: <from 3>
    close_with_commit: <from 3>
```

Then set **Intake complete: yes — <date>** at the top, and start the first
TDD cycle (CLAUDE.md § The TDD Cycle).
