# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-29-compliance-monitor.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""The six checks of agents/compliance_monitor.md, run deterministically. Each returns
{"status": PASS|FAIL|SKIP, "details": [...]}; run_all builds the JSON report."""
import os
import re
import subprocess
from datetime import datetime, timezone

import compliance_docs as docs_io
from advisory_dismissals import dismissal_problem, load_dismissals

CHECKS = ["file_registration", "line_count_accuracy", "interface_contracts",
          "version_incremented", "removed_files_cleaned", "advisory_dismissals_reviewed"]
CODE_EXT = (".py", ".js", ".ts", ".go", ".rs", ".java", ".cs", ".sh", ".rb")
BACKTICK = re.compile(r"`([^`]+)`")
VERSION = re.compile(r"^Version:\s*(\d+(?:\.\d+)*)", re.M)


def _result(details, fail=True):
    return {"status": "FAIL" if details and fail else "PASS", "details": details}


def file_registration(root, config):
    pre, modules = config.get("pre_commit") or {}, (config.get("read_gate") or {}).get("module_map") or {}
    texts = docs_io.audited_docs(root, config)
    bad = []
    for rel in sorted(docs_io.project_files(root)):
        if not rel.endswith(CODE_EXT) or rel.endswith("__init__.py"):
            continue
        if not any(rel.startswith(d) for d in pre.get("source_dirs") or []):
            continue
        name = os.path.basename(rel)
        ctx = [m["context_file"] for m in modules.values() if rel.startswith(m.get("source_dir", "\0"))]
        for doc in ["CONTEXT.md"] + ctx:
            if name not in texts.get(doc, ""):
                bad.append({"file": rel, "missing_from": doc})
    return _result(bad)


def line_count_accuracy(root, config):
    files = docs_io.project_files(root)
    names = {}
    for rel in files:
        names.setdefault(os.path.basename(rel), []).append(rel)
    bad = []
    for doc, text in docs_io.audited_docs(root, config).items():
        text = docs_io.without_history(text, config)
        for rel in sorted(files):
            forms = {rel} | ({os.path.basename(rel)} if len(names[os.path.basename(rel)]) == 1 else set())
            for form in forms:
                for m in re.finditer(r"(?<![\w/.-])" + re.escape(form) + r"`?\s*\(\s*(\d+)(?: lines)?\)", text):
                    actual = docs_io.line_count(root, rel)
                    if int(m.group(1)) != actual:
                        bad.append({"file": rel, "documented": int(m.group(1)), "actual": actual,
                                    "context_file": doc})
    return _result(bad)


def _contract_rows(text):
    """(header cells, data rows) of the first table under an Interface Contracts heading."""
    lines = text.split("Interface Contracts", 1)[1].splitlines() if "Interface Contracts" in text else []
    table = [l for l in lines[1:] if l.startswith("|")] if lines else []
    table = table[:next((i for i, l in enumerate(table) if not l.startswith("|")), len(table))]
    cells = [[c.strip() for c in l.strip("|").split("|")] for l in table]
    return (cells[0], cells[2:]) if len(cells) > 2 else ([], [])


def interface_contracts(root, config):
    header, rows = _contract_rows(docs_io.audited_docs(root, config).get("CONTEXT.md", ""))
    cols = [i for i, h in enumerate(header) if "producer" in h.lower() or "consumer" in h.lower()]
    bad = []
    for n, row in enumerate(rows, 1):
        for i in cols:
            for token in BACKTICK.findall(row[i] if i < len(row) else ""):
                looks_like_path = "/" in token or re.search(r"\.\w+$", token)
                if looks_like_path and not docs_io.is_placeholder(token) \
                        and not os.path.exists(os.path.join(root, token)):
                    bad.append({"file": token, "row": n})
    return _result(bad)


def _git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def version_incremented(root, config, base):
    if not base:
        return {"status": "SKIP", "details": ["no session base commit to compare against"]}
    changed = _git(root, "diff", "--name-only", base).stdout.split()
    bad = []
    exempt = set(docs_io.setting(config, "version_exempt"))
    for rel in sorted(f for f in changed if f.endswith(".md") and f not in exempt
                      and os.path.exists(os.path.join(root, f))):
        old = _git(root, "show", f"{base}:{rel}")
        if old.returncode != 0:
            continue   # created this session
        was, now = VERSION.search(old.stdout), VERSION.search(open(os.path.join(root, rel)).read())
        was, now = (was.group(1) if was else None), (now.group(1) if now else None)
        key = lambda v: tuple(int(x) for x in v.split("."))
        if now is None or (was is not None and key(now) <= key(was)):
            bad.append({"file": rel, "old": was, "current": now})
    return _result(bad)


def removed_files_cleaned(root, config):
    exts = tuple("." + e for e in docs_io.setting(config, "path_extensions"))
    bad = []
    for doc, text in docs_io.audited_docs(root, config).items():
        live = docs_io.unplanned_lines(docs_io.without_history(text, config), config)
        for token in sorted(set(BACKTICK.findall(live))):
            if "/" in token and token.endswith(exts) and not docs_io.is_placeholder(token) \
                    and not os.path.exists(os.path.join(root, token)):
                bad.append({"file": token, "context_file": doc})
    return _result(bad)


def advisory_dismissals_reviewed(root, config):
    adv = config.get("advisory") or {}
    path = os.path.join(root, adv.get("dismissal_log", ".claude/advisory_dismissals.json"))
    if not os.path.exists(path):
        return {"status": "SKIP", "details": ["no dismissals file"]}
    least = adv.get("min_justification_length", 20)
    bad = []
    for e in load_dismissals(path):
        problem = dismissal_problem(root, e, least)
        if problem:
            bad.append({"file": e.get("file"), "line": e.get("line"), "problem": problem})
    return _result(bad)


def run_all(root, config, base):
    checks = {n: (version_incremented(root, config, base) if n == "version_incremented"
                  else globals()[n](root, config)) for n in CHECKS}
    statuses = [c["status"] for c in checks.values()]
    return {"timestamp": datetime.now(timezone.utc).isoformat(), "base": base, "checks": checks,
            "summary": {"passed": statuses.count("PASS"), "failed": statuses.count("FAIL"),
                        "warnings": statuses.count("WARNING"), "skipped": statuses.count("SKIP")}}
