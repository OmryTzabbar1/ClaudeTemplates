# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-29-compliance-monitor.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Reading the project for the compliance checks: which files exist, which docs to
audit, and the doc text with its history sections (Recent Changes, session logs)
removed — history records what WAS true, so it is never checked against today."""
import glob
import os
import re
import subprocess

DEFAULTS = {"docs": ["CONTEXT.md", "ContextModuleDocumentation/CONTEXT_*.md"],
            "history_headings": ["Recent Changes", "Session log", "Changelog"],
            "path_extensions": ["py", "md", "yaml", "yml", "sh", "json", "toml", "js", "ts"],
            "planned_markers": ["planned"], "version_exempt": ["docs/PROGRESS.md"]}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv"}
PLACEHOLDER = re.compile(r"[<>*{}\s]|NN|YYYY")
HEADING = re.compile(r"^(#+)\s+(.*)")


def setting(config, key):
    return (config.get("compliance_monitor") or {}).get(key, DEFAULTS[key])


def project_files(root):
    """Project-relative paths: git's tracked + untracked-not-ignored, else a walk."""
    try:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                             cwd=root, capture_output=True, text=True, check=True).stdout
        files = [f for f in out.splitlines() if f]
        if files:
            return [f for f in files if os.path.isfile(os.path.join(root, f))]
    except (OSError, subprocess.CalledProcessError):
        pass
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        found += [os.path.relpath(os.path.join(dirpath, f), root).replace(os.sep, "/") for f in filenames]
    return found


def audited_docs(root, config):
    """{relative path: text} for every doc the checks read."""
    docs = {}
    for pattern in setting(config, "docs"):
        for path in sorted(glob.glob(os.path.join(root, pattern))):
            docs[os.path.relpath(path, root).replace(os.sep, "/")] = open(path, encoding="utf-8").read()
    return docs


def without_history(text, config):
    """The text minus every section whose heading names a history section."""
    words = [w.lower() for w in setting(config, "history_headings")]
    keep, skip_level = [], None
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            level = len(m.group(1))
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if skip_level is None and any(w in m.group(2).lower() for w in words):
                skip_level = level
        if skip_level is None:
            keep.append(line)
    return "\n".join(keep)


def line_count(root, rel):
    """What `wc -l` reports: newline characters, so an unterminated last line is not counted."""
    with open(os.path.join(root, rel), "rb") as f:
        return f.read().count(b"\n")


def unplanned_lines(text, config):
    """The text minus lines that mark what they name as not yet written."""
    marks = [m.lower() for m in setting(config, "planned_markers")]
    return "\n".join(l for l in text.splitlines() if not any(m in l.lower() for m in marks))


def is_placeholder(token):
    return bool(PLACEHOLDER.search(token))
