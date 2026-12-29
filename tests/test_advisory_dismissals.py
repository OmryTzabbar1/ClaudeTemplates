# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-29-bash-gate-and-dismissals.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""Tests for hooks/advisory_dismissals.py — dismissals keyed on line text, not line number."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks"))
import advisory_dismissals as ad  # noqa: E402


def test_log_records_the_line_text_and_keys_are_per_file(tmp_path):
    src = tmp_path / "a.py"
    src.write_text("import os\n    OK = 200  \n")
    log = str(tmp_path / ".claude" / "d.json")
    ad.log_dismissal(log, str(src), 2, "magic number", "protocol constant, not tunable")
    entries = ad.load_dismissals(log)
    assert entries[0]["text"] == "OK = 200"
    assert ad.dismissed_keys(entries, str(src)) == {("OK = 200", "magic number")}
    assert ad.dismissed_keys(entries, "other.py") == set()
    assert ad.line_text(str(src), 9) == "" and ad.load_dismissals(str(tmp_path / "none")) == []


def test_a_dismissal_stands_while_its_line_exists_anywhere_in_the_file(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\nOK = 200\n")
    entry = {"file": "a.py", "text": "OK = 200", "reason": "protocol constant, not tunable"}
    assert ad.dismissal_problem(str(tmp_path), entry, 20) is None
    assert ad.dismissal_problem(str(tmp_path), dict(entry, text="GONE = 1"), 20) == "line no longer in the file"
    assert ad.dismissal_problem(str(tmp_path), dict(entry, reason="short"), 20).startswith("reason")
