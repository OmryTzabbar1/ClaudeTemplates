# Area: Hooks
# PRD: docs/superpowers/plans/2026-12-29-bash-gate-and-dismissals.md
# NOTE: After making any changes to this file, read CLAUDE.md, follow the guidelines, and update the relevant docs.
"""What a Bash command may write or read, for the read gate. Bash is free text, so this is
a deliberately conservative heuristic: a command that mentions a gated path AND contains any
write marker is treated as writing every gated path it mentions. A false alarm costs one
CONTEXT read; a miss would let a module change without its context."""
import re

PATH_CHARS = r"[\w./-]"
HARMLESS_REDIRECT = re.compile(r"\d*>&\d|\d*>>?\s*/dev/null")
WRITE_MARKERS = [
    r"(?<![<\-=])>>?\s*['\"]?" + PATH_CHARS,   # shell redirect into a file
    r"\bsed\b[^|;&\n]*\s-i", r"\bperl\b[^|;&\n]*\s-\w*i", r"\btee\b",
    r"\b(cp|mv|rm|truncate|install)\s", r"\bgit\s+(mv|rm|checkout|restore)\b",
    r"open\([^)]*['\"][wax]\+?b?['\"]", r"\.write(_text|_bytes)?\(", r"\bshutil\.(copy|move)",
]
READ_VERBS = re.compile(r"\b(cat|sed\s+-n|head|tail|less|more|bat|nl)\b")


def _relative(token, root):
    root = root.rstrip("/") + "/"
    return token[len(root):] if token.startswith(root) else token.removeprefix("./")


def mentioned_paths(command, prefixes, root):
    """Paths in the command (absolute ones made root-relative) under any prefix, in order."""
    found = []
    for token in re.findall(r"/?" + PATH_CHARS + "+", command):
        rel = _relative(token, root)
        hit = any(rel == p.rstrip("/") or rel.startswith(p.rstrip("/") + "/") for p in prefixes)
        if hit and rel not in found:
            found.append(rel)
    return found


def writes(command):
    """True if the command contains any write marker (harmless redirects removed)."""
    text = HARMLESS_REDIRECT.sub(" ", command)
    return any(re.search(marker, text) for marker in WRITE_MARKERS)


def written_paths(command, source_dirs, root):
    """Gated paths the command may write: all it mentions, if it writes anything at all."""
    return mentioned_paths(command, source_dirs, root) if writes(command) else []


def read_paths(command, docs, root):
    """Docs the command shows (cat/sed -n/head/...), unless it also writes."""
    if writes(command) or not READ_VERBS.search(command):
        return []
    found = mentioned_paths(command, docs, root)
    return [d for d in found if d in docs]
