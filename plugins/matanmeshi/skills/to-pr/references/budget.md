# Budget: measuring, gating, calibrating

## Measuring

`scripts/cost.py` prices the run from Claude Code's transcripts (`~/.claude/projects/`): every session that
printed the run's marker, from the marker on, plus the subagents those sessions started after it. Prices are in
`scripts/prices.json` (from Anthropic's pricing page; update it in a plugin release when prices change).

```
python3 <skill>/scripts/cost.py mark   <run-id>
python3 <skill>/scripts/cost.py report <run-id> [--extra-usd N] [--json]
python3 <skill>/scripts/cost.py check  <run-id> --cap USD --projected USD [--extra-usd N]
```

- **External AI spend** (another provider's API in live tests, an eval harness) isn't in the transcripts. Measure
  it from that run's own output when it reports usage, else estimate it from calls × price; add it to the plan's
  budget table and pass the running total as `--extra-usd`.
- `report` also prints the latest session's context size. Past ~200k tokens the orchestrator is too heavy: keep
  delegating, and rely on `plan.md` when the conversation is compacted.
- A warning about an unpriced model means `prices.json` lacks it: the fallback price was used; say so in the plan.
- The numbers are the API-price equivalent of what the run used. On a subscription plan they measure usage
  against the user's limits, not money; the cap applies the same way.

## Gating

Before every phase and plan step: `check` with that step's estimate. Exit 3 halts the run (SKILL.md
guardrails). Also re-estimate the remaining phases whenever a step costs more than 1.5× its estimate, and halt
early if the new total passes the cap rather than discovering it later.

## Calibrating

Each finished run appends one line to `~/.claude/matanmeshi/to-pr/calibration.md` (create the folder and a
header row if missing), a per-user file that plugin updates don't touch:

```
| date | repo | run id | size (files, +/- lines) | shape (who did what) | live tests | estimate $ | actual $ | notes |
```

Grilling reads it to estimate: find runs of similar size and shape, and scale. With no history, start from:
orchestrator-only small change $2–5; one implementer subagent plus reviews $6–12; several subagents, reviews,
and a fix round $12–25; live paid calls are extra and estimated per call. Each review round is about $1–3,
each CI fix attempt $0.5–2.
