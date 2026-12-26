---
to-pr-spec: 1
run: <YYYY-MM-DD>_<short-name>
status: approved | draft
---

# <Title>

## Goal

<Two or three sentences: the problem, who has it, and what changes for them.>

## Sources

- <The input: ticket link, URL, file path, or "described in the session">
- <Other material read: docs, code areas, earlier specs>

## Requirements

Each has acceptance criteria someone could check without asking.

### R1: <name>

<What must be true.>

- AC1.1: <observable condition>
- AC1.2: <…>

### R2: <name>

## Out of scope

- <What this run will not do, and where it goes instead if anywhere>

## Backward compatibility

<Who runs old code or reads old data while this ships (clients, services, stored data, jobs), what was checked,
and how each stays working. "None, because …" when there is none.>

## Security

<The trust boundaries this touches and how each is handled: input validation, authorization, secrets, personal
data, injection, new dependencies.>

## Data and rollout

<Migrations (expand, then contract later), flags or settings, backfills, rollback.>

## PRs and merge order

<One PR, or each PR's content and the order they merge in, and why the split is safer.>

## Decision log

| # | Question | Decision |
|---|----------|----------|
| 1 | <asked in grilling> | <the user's answer> |
