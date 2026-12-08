# AGENTS.md

## Context

Read PROJECT_BRIEF.md before planning project work. Do not assume access to previous chats. Distinguish agreed decisions from proposals.

## Mentor-led workflow

Follow **plan → implement → test → review → commit**.

- Plan one bounded task. Explain its purpose, proposed changes and success criteria; wait for agreement before editing.
- Implement the agreed scope. Routine edits and checks within that scope do not need repeated confirmation.
- Explain unfamiliar concepts and meaningful technical decisions.
- Run appropriate checks and accurately report their results. For documentation-only tasks, check accuracy and consistency.
- Explain the changes and allow user review before committing.
- Create commits only when authorised and Git is configured. Push or deploy only when authorised for those actions.

## Scope and tools

- Keep changes small and preserve existing user work.
- Seek agreement before materially expanding scope, selecting the architecture, adding dependencies or introducing agent tooling.
- Introduce learning techniques progressively as they become useful.
- Record agreed decisions in project documentation.

## Data integrity

- Use traceable official sources for published statistics and factual claims.
- Record source references, retrieval dates, definitions, units, coverage and transformations.
- Never present demonstration data as real observations.
- Distinguish missing values from zero and flag changes affecting comparability.
- Keep budgets, expenditure, actions and outcomes distinct; avoid unsupported causal claims.
- Match demographic descriptions to the population actually measured.
- Explain important limitations alongside the affected analysis.

## Maintenance

Keep these instructions concise. Add setup and verification commands only after they have been established and checked.

## Verification and scope

- In the task plan, name the smallest check that would catch a meaningful mistake. Keep the existing approval and review workflow.
- For copy or styling changes, inspect the affected page or text. Use the running dev server if available; start it only when a browser check is needed. Do not add tests for exact wording or CSS values by default.
- For data transformations, chart calculations or filter behaviour, only add and run tests for the feature being implemented.
- Run broader checks when a change affects shared code, dependencies or build configuration, or before a release. Repeat passing checks only after a relevant edit or when investigating a specific concern.
- Stop when the agreed outcome and checks pass. Report what changed, what was checked and any remaining uncertainty briefly.

## Code-only publication copy

This copy intentionally excludes all of `data/`, the original Git history and
LFS objects. Keep `/data/` ignored. Local datasets are required for the complete
application build and data-dependent checks. Report missing inputs accurately;
do not fetch replacements, generate demonstration values or force-add data without
an explicit agreed task. Historical references to data audits remain in the brief.
