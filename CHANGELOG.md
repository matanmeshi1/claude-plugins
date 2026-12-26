# Changelog

## matanmeshi 0.1.1

- to-pr pushes nothing once CI is green: the plan is brought up to date in the push that opens the PR, CI fixes
  carry their own plan update, and the wrap-up is a PR comment. A run is finished when its PR is merged or closed.
  Plan format 2 drops the `done` status; format 1 plans still resume.

## matanmeshi 0.1.0

- First release: the to-pr skill.
