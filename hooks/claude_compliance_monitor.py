#!/usr/bin/env python3
# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-29-compliance-monitor.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Claude Code hook + command: the compliance monitor (agents/compliance_monitor.md).

  start   SessionStart: record the session's base commit (kept across resume and
          compaction) and show Claude the last report's failures, if any.
  stop    Stop: run the six checks, write the JSON report, and tell the USER in one
          line when a check fails. Never blocks: docs may lag mid-session.
  report  On demand (session end): print the full report; exit 1 on any FAIL.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compliance_checks import run_all  # noqa: E402
from hook_io import emit_context, enter_project_root, load_config, read_event  # noqa: E402

MARK = {"PASS": "✓ PASS", "FAIL": "✗ FAIL", "WARNING": "⚠ WARN", "SKIP": "— SKIP"}
KEEP_BASE_ON = ("resume", "compact")


def _paths(config):
    mon = config.get("compliance_monitor") or {}
    return (mon.get("report_path", ".claude/last_compliance_report.json"),
            mon.get("session_state_file", ".claude/compliance_session.json"))


def _read(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _write(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def failures(report):
    """'check: first detail' for every failing check."""
    return [f"{name}: {json.dumps(c['details'][0]) if c['details'] else ''} ({len(c['details'])})"
            for name, c in report.get("checks", {}).items() if c.get("status") == "FAIL"]


def start(event, config):
    report_path, state_path = _paths(config)
    old = _read(state_path) or {}
    if not (event.get("source") in KEEP_BASE_ON and old.get("base")):
        head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
        _write(state_path, {"base": head.stdout.strip() if head.returncode == 0 else None})
    last = _read(report_path)
    if last and (last.get("summary") or {}).get("failed"):
        emit_context("SessionStart", "COMPLIANCE: the last report (" + str(last.get("timestamp"))
                     + ") has failures to resolve:\n" + "\n".join(failures(last)))


def _run(config):
    report_path, state_path = _paths(config)
    report = run_all(os.getcwd(), config, (_read(state_path) or {}).get("base"))
    _write(report_path, report)
    return report


def stop(config):
    report = _run(config)
    if report["summary"]["failed"]:
        print(json.dumps({"systemMessage": "Compliance monitor: " + "; ".join(failures(report))
                          + " — run `python3 hooks/claude_compliance_monitor.py report`"}))


def report_cmd(config):
    report = _run(config)
    print(f"COMPLIANCE REPORT — {report['timestamp'][:10]}\n===============================")
    for name, c in report["checks"].items():
        print(f"{MARK[c['status']]}  {name}: {len(c['details'])} item(s)")
        for d in c["details"][:20] if c["status"] == "FAIL" else []:
            print(f"    {json.dumps(d)}")
    print(f"\n{report['summary']['failed']} check(s) failing.")
    return 1 if report["summary"]["failed"] else 0


def main(argv):
    event = {} if sys.stdin.isatty() else read_event()   # a terminal run has no event
    enter_project_root(event)
    config = load_config()
    mode = argv[1] if len(argv) > 1 else "report"
    if mode == "start":
        start(event, config)
    elif mode == "stop":
        stop(config)
    else:
        return report_cmd(config)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
