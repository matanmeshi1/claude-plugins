# Execution: steps, briefs, the loop

## Shaping the steps

- A **step** is one coherent change that leaves the branch working: its code, its tests, and its checks pass
  at the end of it. Order steps so each builds on green ground (domain logic and its tests before the API, the
  API before the client).
- Each step names its **owner**: `orchestrator` for small edits, or a subagent with its model and effort as the
  approved execution says. A subagent's step must fit in about 150k tokens of its context: what it reads plus
  what it writes. Too big: split it.
- Each step names the verification rows it satisfies and the commands that prove them.
- Tests come with the code that needs them, written first where the stack allows (red, then green). A UI change
  gets a check that drives the real app, the way the repo's own docs say to run it.
- The last steps are always: full verification, reviews (Phase 5), PR and CI (Phase 6), wrap-up (Phase 7).

## The loop, per step

1. **Budget**: `cost.py check` with the step's estimate (budget.md). Over: halt.
2. **Brief**: for a subagent, write `<run folder>/.work/<step>-brief.md` from [templates/brief.md](../templates/brief.md):
   the goal, the requirement ids and their acceptance criteria quoted from the spec, the files to start from,
   the repo rules that apply, the commands to run, and where to write its report. Include only what the step
   needs; the subagent reads the code itself.
3. **Implement**: the orchestrator does it, or dispatches the subagent with the `Agent` tool: the brief's path
   in the prompt, the model and `effort` from the plan (the approved execution is the instruction that allows
   setting effort), the worktree's absolute path as where to work. At most 3 subagents run at once, and two
   never edit the same files at the same time.
4. **Verify**: the step's commands, run by its owner and re-run by the orchestrator when cheap (typecheck, unit
   tests). Read the report: it ends with what was run and the outcome.
5. **Record**: check the step in `plan.md`, fill its commit and verification rows, update "Resume here". Only the
   orchestrator edits `plan.md`.
6. **Commit**: the step's changes (and `plan.md` when tracked), with a message that says what changed and why. Push
   when the plan says (at least before Phase 6).

## When a step fails

A step whose checks fail gets up to **3 fix attempts** (by its owner, or a fresh fix subagent at high effort with
the failure output and the report). Still red: mark it `blocked` in `plan.md` with what was tried and the last
error, commit (when tracked), and halt for the user. A regression the branch caused is fixed or reverted, never
left. A bug that was already there before the branch is recorded under "Pre-existing bugs" with evidence and left alone,
unless a requirement can't be met without fixing it (then it becomes a step).

## Subagent rules (copied into every brief)

- Work only in the worktree; touch only the files the step needs. Follow the repo's conventions and its
  `CLAUDE.md` / `AGENTS.md`.
- Write the simplest code that meets the acceptance criteria: clear names, small functions, existing patterns
  and helpers reused, no dead code, no speculative options, comments only where the reason isn't obvious.
- Validate input at trust boundaries, enforce permissions server-side, parameterize queries, keep secrets and
  personal data out of code and logs, add no dependency the brief didn't approve.
- Don't edit `spec.md` or `plan.md`; don't push, merge, deploy or touch production.
- Finish with a report file (path in the brief) and a reply of at most 20 lines: what changed (files), what was
  run and its result, anything left open or surprising, and pre-existing bugs seen.

## Context

The orchestrator reads briefs, reports, `plan.md` and short diffs (`git diff --stat`, a file when needed), never
whole areas of code. Long outputs (test logs, CI logs) go to files under `.work/` and are read in part. After a
compaction or in a new session: re-read `plan.md` and continue; the conversation is not needed.
