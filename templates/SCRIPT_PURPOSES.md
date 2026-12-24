# SCRIPT_PURPOSES.md

Version: 0.1.0

<!--
This is the EMPTY TEMPLATE. setup.sh copies it to `docs/SCRIPT_PURPOSES.md`
in your downstream project. Fill in both sections as your codebase grows.

Purpose of this file: it is the durable bridge between your project's
*reader-facing deliverable* — a report, a website, an API spec, a UI
release, a paper, a dashboard — and the source code that actually
produces the numbers, screens, endpoints, or claims in that deliverable.

Without it, the link between "what we shipped" and "which file produced
this" lives only in the heads of whoever wrote the code. Six months
later, that knowledge is gone. CONTEXT files describe modules; this file
describes *outputs* and traces them back to scripts.

Two views, in this order:
  1. Deliverable → Code Provenance — a reader of the deliverable can find
     the producing script.
  2. Script Registry — a developer in the codebase can find what each
     file does and which deliverable sections depend on it.

Maintenance is enforced by:
  - CLAUDE.md Tier 2 "Register every new file" rule
  - CLAUDE.md Pre-Completion Compliance Checklist (advisory bullet)
  - Every CONTEXT_<module>.md Module Change Checklist
-->

---

## What "deliverable" means in this project

[Edit this section before anything else.] State concretely what your
project produces that a non-developer reads, runs, or evaluates. Examples:

- **Analysis report** — a hand-curated DOCX/PDF that quotes numbers from
  the pipeline (statistical projects, research repos)
- **Web app** — pages and flows a user sees in production (frontend repos)
- **Public API** — endpoints documented in an OpenAPI spec (service repos)
- **Released library** — public functions in the package's docs (library repos)
- **Game build** — scenes, mechanics, and rules a player experiences (Unity/Unreal)

The deliverable's location: [`output/REPORT.docx` | `https://prod.example.com` |
`docs/api/openapi.yaml` | `dist/<package>` | `Builds/<platform>/`].

---

## Deliverable → Code Provenance

For each section, screen, endpoint, or feature in the deliverable, list
the producing script(s). One row per quotable number / one row per
endpoint / one row per screen — at the granularity a maintainer would
ask "where does THIS come from?"

Suggested table shape (adapt as needed):

| Deliverable element | Producing script(s) |
|---|---|
| [Section 1 / Endpoint POST /foo / Screen "Login"] | `src/[file].py:[function]` |
| [Specific number / claim / behavior] | `src/[file].py:[function]` |
| [Figure / table / generated asset] | `src/[file].py:[function]` → `[output/path]` |

If the deliverable is structured (chapters, routes, scenes), use those
as section headings here and put a sub-table under each.

### Stale-content policy

If a number, claim, or screen in the deliverable drifts from the current
code (someone hand-edited the report, a stale screenshot, an outdated
API doc), leave the registry **honest**: mark the row with `⚠` and note
both the deliverable's value and the current value. Do NOT silently fix
the deliverable from this file — only the deliverable's owner edits it.
Spotting drift is part of this file's job.

---

## Script Registry

For each source file under `src/` (or your equivalent): location, line
count, single-sentence purpose, public functions/classes, what it
produces, which deliverable sections it backs.

Suggested per-script entry:

```
#### `src/[module]/[file].py` (N lines)

- **Purpose:** [one sentence — what the file is responsible for]
- **Public:** [exported function / class names]
- **Internal:** [private helpers, if relevant]
- **Produces:** [what file/object/effect, with path/format]
- **Backs:** [which Deliverable → Code Provenance rows depend on this file
   — or "internal — does not surface in the deliverable" if applicable]
```

Group entries by module to mirror your `CONTEXT_<module>.md` files. The
order should be: module-by-module, then within each module by load
order (utilities/helpers first, public entry points last).

### [Module 1]

[populated entries]

### [Module 2]

[populated entries]

---

## Maintenance Rules

These rules govern this file. They are also referenced (by name) in
`CLAUDE.md` and every `CONTEXT_<module>.md` Module Change Checklist.

1. **Every new source file** registers in [Script Registry](#script-registry)
   in the same task that creates it. Required fields: path, line count,
   public symbols, one-sentence purpose, what it produces, which
   deliverable sections it backs (or "internal" if none).

2. **Every new deliverable element** (a new figure, table, screen,
   endpoint, scene, public function in the library) registers as a row
   under [Deliverable → Code Provenance](#deliverable--code-provenance)
   pointing at the producing script(s).

3. **Behavior changes** that surface differently in the deliverable
   (renamed return-dict key, changed primary specification, new visible
   side effect) update the relevant row in both sections AND a Recent
   Changes bullet in the corresponding `ContextModuleDocumentation/CONTEXT_<module>.md`.

4. **Stale-content tracking** — when the deliverable drifts from current
   code, mark the affected provenance row with `⚠` and note both values.
   This file does not edit the deliverable; only flags drift.

5. **Version bumps** — patch for typo / line-count fixes; minor for new
   entries or behavior notes; major for structural reorganization.

6. **File location** — keep this file at `docs/SCRIPT_PURPOSES.md`. It is
   referenced by name from `CLAUDE.md` and every module CONTEXT file.
   If you move it, update those references first.
