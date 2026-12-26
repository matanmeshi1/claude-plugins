---
to-pr-plan: 1
run: <YYYY-MM-DD>_<short-name>
status: executing | blocked | over-budget | reviewing | ci | done
branch: to-pr/<run-id>
worktree: .claude/worktrees/<run-id>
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
- [ ] N-3. Full verification: every row below re-run on the final branch
- [ ] N-2. Reviews (code, security, spec), at most 2 rounds
- [ ] N-1. PR(s) opened, CI loop (at most 5 attempts)
- [ ] N. Wrap-up: cost recorded, calibration line, worktree removed, report sent

## Verification

| Row | Requirement | Check (test, command, app check) | Result | Evidence |
|-----|-------------|----------------------------------|--------|----------|
| V1 | R1 AC1.1 | | | |

## Review findings

| # | Source | Finding | Severity | Outcome |
|---|--------|---------|----------|---------|

## CI

PR(s): <links, merge order>

| Attempt | What failed | Cause | Fix (commit) | Result |
|--------:|-------------|-------|--------------|--------|

## Pre-existing bugs

| Bug | Evidence | Suggested next step |
|-----|----------|---------------------|

## Log

- <date>: <what happened, halts, user decisions after approval>
