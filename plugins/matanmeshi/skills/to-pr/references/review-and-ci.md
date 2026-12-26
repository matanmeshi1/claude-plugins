# Review, PR, CI

## Reviews (Phase 5)

Run all three on the branch's diff against its base (`origin/<default-branch>...HEAD`):

1. **Code review**: the `code-review` skill at `high` on the branch; without it, a fresh subagent (Opus, high)
   reviewing for correctness bugs, regressions in callers, and broken repo rules.
2. **Security review**: the `security-review` skill; without it, a fresh subagent with the security surface from
   the spec and this list: injection (SQL, shell, template, prompt), authorization on every new path, secrets
   in code or logs, unsafe deserialization or file handling, SSRF and outbound calls, personal data exposure,
   new dependencies and their versions.
3. **Spec compliance and design**: a fresh subagent (Sonnet or Opus, high) given `spec.md`, the verification table
   and the diff: is every requirement met as written, is anything built that the spec didn't ask for, does the
   backward-compatibility section hold, and is the code tidy (names, duplication, dead code, the repo's patterns).

Triage each finding: **must-fix** (a bug, a security issue, a requirement unmet, a backward-compatibility break),
**should-fix** (clarity or design, cheap now), or **dismissed** (with the reason). Fix must-fix and should-fix
through the execution loop, then re-run the reviews that found them. **At most 2 rounds**; must-fix findings still
open after that halt the run for the user. Record every finding and its outcome in `plan.md`.

## The PR (Phase 6)

- Push the branch and open the PR with `gh pr create` (draft only if the plan says). Several PRs: open them in
  merge order; dependent ones stacked (each based on the previous branch), independent ones based on the default
  branch; each body states the order and what must merge first.
- **The body** follows the repo's PR template and its rules (`CLAUDE.md` sections it requires) first; with none,
  the `mattpocock-skills:pr` skill's format if installed. It always carries: the spec (a link to `spec.md` when tracked; untracked, its goal and requirements in a
  collapsed `<details>` block), the summary,
  the verification table's outcome (what was run, how the UI was checked), backward compatibility (what was
  checked, the result), the security review's outcome, pre-existing bugs found, and the run's cost.

## The CI loop

1. Wait for checks: `gh pr checks <pr> --watch` (with a timeout matching the repo's CI length), then read failed
   logs (`gh run view <id> --log-failed`, saved to `.work/`, read in part) and automated comments and reviews
   (`gh pr view <pr> --comments`, `gh api repos/{owner}/{repo}/pulls/<pr>/comments`).
2. Decide per failure or comment:
   - **Caused by the branch**: fix it through the execution loop, push. Each push that fixes something CI or a
     bot reported is one **attempt**; record it in the plan's CI table (when tracked, in that same commit).
   - **Not caused by the branch**: the same failure on the default branch's latest run, infrastructure or
     runner errors, missing secrets, a flaky test that passes on re-run, a broken workflow: **stop the loop**,
     put the evidence in the wrap-up comment (no commit), and tell the user. Re-running a job once to tell
     flakiness from failure is allowed.
   - **A bot's suggestion** that's wrong or out of scope: dismiss it, with the reason in the wrap-up comment.
3. Stop after **5 attempts** even if red, and report. Human review comments are summarized for the user, not
   answered or acted on by the run.
