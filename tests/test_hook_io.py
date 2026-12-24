# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-23-hook-stdin-io.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/hook_io.py — the shared Claude Code hook I/O helpers."""
import io
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks"))
import hook_io  # noqa: E402


def test_read_event_parses_stdin_json():
    assert hook_io.read_event(io.StringIO('{"tool_name": "Read"}')) == {"tool_name": "Read"}


@pytest.mark.parametrize("raw", ["", "not json", "[1, 2]"])
def test_read_event_returns_empty_dict_for_unusable_input(raw):
    assert hook_io.read_event(io.StringIO(raw)) == {}


def test_tool_file_path_reads_file_path():
    assert hook_io.tool_file_path({"tool_input": {"file_path": "/p/a.py"}}) == "/p/a.py"


def test_tool_file_path_falls_back_to_notebook_path():
    assert hook_io.tool_file_path({"tool_input": {"notebook_path": "/p/n.ipynb"}}) == "/p/n.ipynb"


def test_tool_file_path_empty_when_missing():
    assert hook_io.tool_file_path({}) == ""


def test_project_root_prefers_env(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    assert hook_io.project_root({"cwd": "/somewhere/else"}) == str(tmp_path)


def test_project_root_falls_back_to_event_cwd(monkeypatch):
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    assert hook_io.project_root({"cwd": "/from/event"}) == "/from/event"


def test_relative_to_root_strips_root(tmp_path):
    assert hook_io.relative_to_root(str(tmp_path / "src" / "a.py"), str(tmp_path)) == "src/a.py"


def test_relative_to_root_keeps_relative_paths():
    assert hook_io.relative_to_root("src/a.py", "/root") == "src/a.py"


def test_relative_to_root_leaves_outside_paths_absolute(tmp_path):
    assert hook_io.relative_to_root("/etc/hosts", str(tmp_path)) == "/etc/hosts"


def test_emit_context_shape(capsys):
    hook_io.emit_context("PostToolUse", "look here")
    out = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert out == {"hookEventName": "PostToolUse", "additionalContext": "look here"}


def test_emit_deny_shape(capsys):
    hook_io.emit_deny("read it first")
    out = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    assert out["permissionDecisionReason"] == "read it first"


@pytest.mark.parametrize("path, expected", [
    ("src/a.py", True), ("src/pkg/__pycache__/a.py", False),
    ("CLAUDE.md", False), ("tests/test_a.py", False)])
def test_is_source_file_matches_pre_commit_scope(path, expected):
    config = {"pre_commit": {"source_dirs": ["src/"], "exclude_dirs": ["__pycache__"]}}
    assert hook_io.is_source_file(path, config) is expected


def test_is_source_file_without_source_dirs_counts_everything():
    assert hook_io.is_source_file("anything.md", {}) is True
