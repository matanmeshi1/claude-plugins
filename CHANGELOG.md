# Changelog

## matanmeshi 0.2.0

- to-pr asks, on its first run in a project, whether specs and plans go into git; the default is no. Untracked,
  the run folder stays in the main checkout, hidden by `.git/info/exclude`, and the PR body carries the spec's
  goal and requirements instead of a link. The answer is kept per user and project (`scripts/project_config.py`).
  Plan format 3 records `specs_in_git`; older plans are tracked.

## matanmeshi 0.1.1

- to-pr pushes nothing once CI is green: the plan is brought up to date in the push that opens the PR, CI fixes
  carry their own plan update, and the wrap-up is a PR comment. A run is finished when its PR is merged or closed.
  Plan format 2 drops the `done` status; format 1 plans still resume.

## matanmeshi 0.1.0

- First release: the to-pr skill.
