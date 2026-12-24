# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Shared fixtures: run a hook exactly the way Claude Code does.

Claude Code passes the hook event as JSON on stdin, sets CLAUDE_PROJECT_DIR,
and may run the command from any working directory (the agent's cwd drifts).
These fixtures reproduce all three, so a hook that reads $FILE_PATH, prints to
the wrong stream, or assumes cwd == project root fails here first.
"""
import json
import os
import subprocess
import sys

import pytest
import yaml

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS_DIR = os.path.join(REPO_ROOT, "hooks")

BASE_CONFIG = {
    "pre_commit": {"max_file_lines": 10, "source_dirs": ["src/"],
                   "exclude_dirs": ["__pycache__"]},
    "advisory": {
        "hardcoded_values": {"warn": [
            {"pattern": r"timeout\s*=\s*\d+", "description": "Possible hardcoded timeout"},
        ]},
        "dismissal_log": ".claude/advisory_dismissals.json",
        "min_justification_length": 20,
    },
    "read_gate": {
        "module_map": {"ingest": {
            "source_dir": "src/ingest/",
            "context_file": "ContextModuleDocumentation/CONTEXT_ingest.md",
        }},
        "session_state_file": ".claude/session_reads.json",
    },
    "token_monitor": {"hard_limit": 100, "warning_threshold": 50, "tokens_per_word": 1.0},
}


@pytest.fixture
def project(tmp_path):
    """A throwaway project root with a compliance_config.yaml."""
    (tmp_path / "compliance_config.yaml").write_text(yaml.safe_dump(BASE_CONFIG))
    (tmp_path / "src" / "ingest").mkdir(parents=True)
    (tmp_path / "ContextModuleDocumentation").mkdir()
    return tmp_path


@pytest.fixture
def run_hook(tmp_path_factory):
    """Run hooks/<name> with a JSON event on stdin, from an unrelated cwd."""
    elsewhere = tmp_path_factory.mktemp("elsewhere")

    def _run(name, event, project, *args):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project))
        env.pop("FILE_PATH", None)
        return subprocess.run(
            [sys.executable, os.path.join(HOOKS_DIR, name), *args],
            input=json.dumps(event), capture_output=True, text=True,
            cwd=str(elsewhere), env=env,
        )
    return _run


def file_event(tool, path, session="s1", event="PreToolUse"):
    """A minimal Claude Code hook event for a file-path tool."""
    return {"session_id": session, "hook_event_name": event,
            "tool_name": tool, "tool_input": {"file_path": str(path)}}


def hook_output(result):
    """Parse a hook's stdout JSON, or None when it printed nothing."""
    out = result.stdout.strip()
    return json.loads(out)["hookSpecificOutput"] if out else None
