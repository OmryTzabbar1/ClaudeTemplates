---
name: tdd-branch-workflow
description: Use before writing any code in a plan task. Creates a task branch, enforces test-first commits, and audits TDD ordering at merge time.
---

# TDD Branch Workflow

Verifiable TDD enforcement for plan tasks via git branch discipline.

**Problem:** You can't verify TDD compliance from a subagent's self-report. Intermediate compile errors during multi-task plans prevent the commit discipline that would make it verifiable.

**Solution:** Branch per task, two-commit enforcement, merge audit.

## Configuration

Set these variables per project. The defaults assume a Unity project structure. Override them for your codebase.

```bash
# Glob pattern for test files (used in first-commit validation)
TEST_PATTERN='^Assets/Tests/.*\.cs$'

# Path prefix for implementation files (used in audit to detect violations)
IMPL_PREFIX='Assets/Scripts/'

# Override examples for other stacks:
# Python:   TEST_PATTERN='^tests/.*\.py$'    IMPL_PREFIX='src/'
# TypeScript: TEST_PATTERN='^__tests__/.*\.ts$' IMPL_PREFIX='src/'
# Go:       TEST_PATTERN='.*_test\.go$'      IMPL_PREFIX='' (test files live alongside source)
```

## When to Use

Every plan task that creates or modifies source files. Invoke this skill before writing any code.

## 1. Branch Per Task

When a subagent begins a task, create a branch. All work happens on that branch.

```bash
# Extract plan name from the plan file path — strip date prefix and extension
# e.g., docs/superpowers/plans/2026-04-10-chain-lightning-redesign.md → chain-lightning-redesign
PLAN_FILE="docs/superpowers/plans/2026-04-10-chain-lightning-redesign.md"
PLAN_NAME=$(basename "$PLAN_FILE" .md | sed 's/^[0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}-//')

# Task number is the task number from the plan (1, 2, 3, etc.)
git checkout -b "task/$PLAN_NAME/$TASK_NUMBER"
```

**Example:** Task 3 of the chain lightning redesign plan:
```bash
git checkout -b task/chain-lightning-redesign/3
```

One branch = one task = one audit unit.

## 2. Two-Commit Enforcement

Within the branch, follow this exact sequence:

### Commit 1: Tests Only

Write your test files. Stage them. Before committing, verify that ONLY test files are staged:

```bash
# Check staged files — every path must match the test pattern
STAGED=$(git diff --cached --name-only)
if [ -z "$STAGED" ]; then
    echo "REJECTED: No files staged. Stage test files before committing."
    exit 1
fi
TEST_FILES=$(echo "$STAGED" | grep "$TEST_PATTERN")
if [ -z "$TEST_FILES" ]; then
    echo "REJECTED: No test files matching $TEST_PATTERN staged."
    exit 1
fi
INVALID=$(echo "$STAGED" | grep -v "$TEST_PATTERN")
if [ -n "$INVALID" ]; then
    echo "REJECTED: First commit must contain only test files ($TEST_PATTERN)"
    echo "Invalid staged files:"
    echo "$INVALID"
    echo ""
    echo "Unstage non-test files before committing."
    exit 1
fi
```

**Invalid first commit paths (must be rejected):**
- Implementation/source files
- Assembly definitions, build configs
- Documentation files
- Any file not matching the test pattern

Commit with `--no-verify` (the pre-commit hook can't handle intermediate compile states):

```bash
git commit --no-verify -m "test: [task description] — failing tests"
```

### Commit 2+: Implementation

Now write the implementation code. Stage and commit:

```bash
git commit --no-verify -m "feat: [task description] — implementation"
```

Additional commits are allowed (fixing tests, adding missed test cases, etc.). The invariant is: **the first commit contains no implementation files.**

## 3. Merge Audit

**Run this BEFORE merging any task branches.** Task branches must exist locally for the audit to inspect them. If a branch is deleted before audit, it cannot be verified and will be missing from the report.

```bash
# Run from the base branch (e.g., main)
# Extract plan name the same way as Branch Per Task:
PLAN_FILE="docs/superpowers/plans/2026-04-10-chain-lightning-redesign.md"
PLAN_NAME=$(basename "$PLAN_FILE" .md | sed 's/^[0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}-//')
BASE_BRANCH="main"

echo "=== TDD MERGE AUDIT: $PLAN_NAME ==="
echo ""

PASS=0
FAIL=0
BRANCHES=$(git branch --list "task/$PLAN_NAME/*" | sed 's/^[* ]*//')

if [ -z "$BRANCHES" ]; then
    echo "ERROR: No task branches found matching task/$PLAN_NAME/*"
    echo "Either branches were deleted before audit, or no tasks used the workflow."
    exit 1
fi

for BRANCH in $BRANCHES
do
    TASK_NUM=$(echo "$BRANCH" | sed "s|task/$PLAN_NAME/||")
    echo "--- Task $TASK_NUM ($BRANCH) ---"

    # Get first commit on this branch (relative to base)
    FIRST_COMMIT=$(git log "$BASE_BRANCH..$BRANCH" --reverse --format="%H" | head -1)

    if [ -z "$FIRST_COMMIT" ]; then
        echo "  SKIP: No commits on branch"
        continue
    fi

    # Check first commit for implementation files
    IMPL_FILES=$(git diff-tree --no-commit-id --name-only -r "$FIRST_COMMIT" | grep "^$IMPL_PREFIX")

    if [ -n "$IMPL_FILES" ]; then
        FAIL=$((FAIL + 1))
        echo "  FAIL: First commit contains implementation files"
        echo "  Commit: $FIRST_COMMIT"
        echo "  Offending files:"
        echo "$IMPL_FILES" | sed 's/^/    /'
    else
        PASS=$((PASS + 1))
        FIRST_FILES=$(git diff-tree --no-commit-id --name-only -r "$FIRST_COMMIT" | head -5)
        echo "  PASS: First commit is test-only"
        echo "  Files: $(echo "$FIRST_FILES" | tr '\n' ', ')"
    fi

    TOTAL_COMMITS=$(git log "$BASE_BRANCH..$BRANCH" --oneline | wc -l | tr -d ' ')
    echo "  Total commits: $TOTAL_COMMITS"
    echo ""
done

echo "=== SUMMARY ==="
echo "Passed: $PASS"
echo "Failed: $FAIL"

if [ "$FAIL" -gt 0 ]; then
    echo "STATUS: TDD VIOLATIONS DETECTED — review flagged branches before merging"
else
    echo "STATUS: ALL TASKS TDD COMPLIANT"
fi
```

### Audit Output Format

Each task produces one of:

```
--- Task 3 (task/chain-lightning-redesign/3) ---
  PASS: First commit is test-only
  Files: Assets/Tests/EditMode/GameConfigDefaultsTests.cs,
  Total commits: 2
```

or:

```
--- Task 4 (task/chain-lightning-redesign/4) ---
  FAIL: First commit contains implementation files
  Commit: a1b2c3d4e5f6
  Offending files:
    Assets/Scripts/Towers/RecursiveLightningAttackData.cs
  Total commits: 1
```

The audit **flags but does not block**. The output is the audit trail. Violations are acceptable **only** when the plan task itself contains an explicit `TDD-EXEMPT: [reason]` annotation. Without that annotation in the plan, a flagged violation is a real failure that must be addressed before merge.

## Subagent Instructions

When dispatching a subagent for a plan task, include this in the prompt:

> Before writing any code, invoke the `tdd-branch-workflow` skill. Create branch `task/{plan-name}/{task-number}`. Write tests first, commit with `--no-verify`. Then write implementation, commit with `--no-verify`. Return to the base branch when done.

## What This Skill Does NOT Do

- Automate merges (you merge manually or via PR)
- Squash commits (the two-commit structure IS the audit trail)
- Manage subagent orchestration (that's subagent-driven-development's job)
- Replace the pre-commit hook (the hook still runs on main branch merges)
