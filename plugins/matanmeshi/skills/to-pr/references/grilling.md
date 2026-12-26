# Grilling: the mandatory branches

Every run's design tree carries these branches beside the ones the feature itself raises. Each needs an
explicit answer, even when the answer is "none, because…", and lands in the spec.

1. **Backward compatibility.** Who runs the old code or reads the old data while the new one ships: installed
   mobile apps, other services, API clients, stored data, queued jobs, config, scheduled tasks, users mid-flow.
   Find in the repo how releases reach each of them (its rules and deploy workflows) and ask the questions they
   raise: additive API changes only? migrations expand first and contract later? a setting to hide behaviour
   until clients catch up? Record what was checked; the PR body repeats it.
2. **Security surface.** What crosses a trust boundary: user input, auth and permissions (who may do this, and
   is it enforced server-side), secrets, files and uploads, outbound calls, personal data and logs, injection
   (SQL, shell, prompt), dependencies added. Ask where the answer is a product decision; look up the rest.
3. **Verification.** How each requirement will be shown to work: automated tests at which level, the repo's
   checks, driving the real app (which build, which device or browser), and whether **live calls to paid
   services** (LLMs, APIs) are needed, how many, and at what cost.
4. **Scope and PR split.** What is out of scope. One PR per repo is the default; propose a split only when
   merging in parts is safer (a migration before its code, a backend before the client that needs it), and then
   the merge order and how each part stays safe alone.
5. **Data and rollout.** Migrations, backfills, feature flags or settings, cleanup of old data, and what a
   rollback looks like.
6. **Budget and execution** (always the last round; see the proposal below).

## The execution proposal

Estimate the run's cost per phase and offer:

- **Recommended**: the execution you believe makes the result reliable. Name who does what (orchestrator alone,
  or which subagents), their models and effort, the review rounds, the live tests, and the estimated cost per
  phase with a total. Say why this shape.
- **One or two cheaper options**, each with its cost and exactly what it gives up (fewer review rounds, Sonnet
  implementers, no live tests, a narrower manual check), so the user trades knowingly.

Base the numbers on the calibration log ([budget.md](budget.md)): runs of similar size and their actual cost.
With no history, use the rough figures there. The option the user picks, adjusted as they say, sets the
**cap**; record it with the per-phase estimates in the plan.
