---
to-pr-plan: 3
run: <YYYY-MM-DD>_<short-name>
status: executing | blocked | over-budget | reviewing | ci
branch: to-pr/<run-id>
worktree: .claude/worktrees/<run-id>
specs_in_git: false
base: origin/<default-branch>
cap_usd: <cap>
---

# Plan: <Title>

## Resume here

<One paragraph kept current by the orchestrator: the phase, the next unchecked step, anything in flight
(a subagent's brief, a CI run), and any halt reason. A new session reads this first.>

## Budget

Cap: $<cap> (agreed <date>). External AI spend so far: $<n>.

| Phase | Estimate $ | Actual $ (cost.py) | Notes |
|-------|-----------:|-------------------:|-------|
| Grill + spec | | | |
| Execute | | | |
| Review | | | |
| PR + CI | | | |
| **Total** | | | |

## Execution

<The approved shape: who does what, models and effort, review rounds, live tests, and why.>

## Steps

- [ ] 1. <step> · owner: <orchestrator | subagent model/effort> · rows: V1, V2 · est $<n> · commit: <sha>
- [ ] 2. <…>
- [ ] N-2. Full verification: every row below re-run on the final branch
- [ ] N-1. Reviews (code, security, spec), at most 2 rounds
- [ ] N. PR(s) opened, CI loop (at most 5 attempts); the wrap-up is a PR comment, never a commit

The run is finished when its PR is merged or closed; this file isn't updated for it.

## Verification

| Row | Requirement | Check (test, command, app check) | Result | Evidence |
|-----|-------------|----------------------------------|--------|----------|
| V1 | R1 AC1.1 | | | |

## Review findings

| # | Source | Finding | Severity | Outcome |
|---|--------|---------|----------|---------|

## CI

PR(s): found by branch `to-pr/<run-id>`; merge order: <order, when several>

Each attempt's row goes into the fix's own commit; a loop that ends without a fix is recorded in the wrap-up comment.

| Attempt | What failed | Cause | Fix (commit) | Result |
|--------:|-------------|-------|--------------|--------|

## Pre-existing bugs

| Bug | Evidence | Suggested next step |
|-----|----------|---------------------|

## Log

- <date>: <what happened, halts, user decisions after approval>
