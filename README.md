# matanmeshi Claude Code plugins

## Install

```
/plugin marketplace add matanmeshi1/claude-plugins
/plugin install matanmeshi@matanmeshi
```

`to-pr` also needs Matt Pocock's skills (it uses their grilling):

```
/plugin install mattpocock-skills@claude-plugins-official
```

Update with `/plugin marketplace update matanmeshi`. A team can enable the plugin per project in
`.claude/settings.json` (`enabledPlugins`, `extraKnownMarketplaces`).

## `/matanmeshi:to-pr`

Turns anything (text, a Jira or Trello ticket, a URL, files, an existing spec) into a pull request:

1. **Grill**: an interview until the design is clear, always covering backward compatibility, security,
   verification, PR split, rollout, and the budget (a recommended execution and cheaper options with costs).
2. **Spec and plan**: `specs/<date>_<name>/spec.md` and `plan.md`. The plan tracks progress, budget,
   verification, review findings and CI attempts, so `/matanmeshi:to-pr resume` picks up in a new session where
   the last one stopped. The first run in a project asks whether they go into git (default: no, kept locally and
   hidden from git); the answer is kept per user in `~/.claude/matanmeshi/to-pr/projects.json`.
3. **Execute** in a git worktree, by the orchestrator alone or with subagents, as the approved plan says.
   Every requirement needs a passing check.
4. **Review**: code review, security review, spec compliance; at most 2 fix rounds.
5. **PR and CI**: opened with the repo's PR rules; at most 5 CI fix attempts; it stops when CI itself is broken.
   Once CI is green it pushes nothing more: the wrap-up (cost, findings) is a PR comment. It never merges.

It asks you only to approve the spec, plan and budget, and when the budget would be passed, a step is blocked,
or an action would reach beyond the branch and PR.

**Budget**: default cap $20 (Claude plus any other AI the run calls). `scripts/cost.py` measures each run from
Claude Code's transcripts; each finished run appends to `~/.claude/matanmeshi/to-pr/calibration.md`, which
later estimates use.

## Compatibility

`spec.md` and `plan.md` carry a format number (`to-pr-spec`, `to-pr-plan`). A new plugin version keeps
resuming runs started by older ones; changing a format means bumping its number and reading the old one too.

## Development

```
python3 -m unittest discover -s plugins/matanmeshi/skills/to-pr/tests
```

To try local changes: `/plugin marketplace add ~/dev/claude-plugins`, then install as above.

## License and contributions

MIT (see `LICENSE`). Pull requests are welcome; only the owner can approve and merge them.
