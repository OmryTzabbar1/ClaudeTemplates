# Compliance monitor: make the checks run

Version: 1.0.0

**Problem.** `agents/compliance_monitor.md` specified six checks (file registration, line counts, interface contracts, version bumps, stale references, advisory dismissals), and `CLAUDE.md` said a report is "injected at session end". Nothing ever ran them: there was no hook, and `agents/` is not a registered subagent location. Downstream projects therefore never got a report, and doc drift accumulated silently (found in the NBA project, 2026-12-29).

**Design.**
- `hooks/compliance_checks.py` + `hooks/compliance_docs.py`: the six checks as deterministic code over the project files and the audited docs (`compliance_monitor.docs`, default `CONTEXT.md` + module CONTEXT files). Sections whose heading names history (`Recent Changes`, `Session log`, `Changelog`) are skipped: they record what was true then. A test file's name is never read as the source file inside it. Counts match `wc -l` (newlines), a line marked `planned` may name a file not yet written, and running-state docs listed in `version_exempt` (default `docs/PROGRESS.md`, which the template keeps unversioned by design) are not version-checked. `agents/compliance_monitor.md` now carries a version and names the code that runs it.
- `hooks/claude_compliance_monitor.py`:
  - `start` (SessionStart): records the session's base commit in `.claude/compliance_session.json` (kept on resume and compaction) and shows Claude the last report's failures.
  - `stop` (Stop): runs the checks, writes `.claude/last_compliance_report.json`, and tells the user in one line on a FAIL. It never blocks: mid-session docs may lag until the closing bookend.
  - `report`: the full human report on demand; exit 1 on any FAIL. Part of the session-end ritual.
- Wired in `.claude/settings.json` and `setup.sh`; config keys in `compliance_config.yaml → compliance_monitor`.

**Tests.** `tests/test_compliance_checks.py` (12), `tests/test_claude_compliance_monitor.py` (4), driven as Claude Code drives hooks (stdin JSON, foreign cwd).
