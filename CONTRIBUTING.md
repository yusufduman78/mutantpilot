# Contributing to MutantPilot

Use English for repository documentation, issues, and pull requests. The same workflow applies to teammates and agents.

## Issue and branch

1. Link every change to an issue. Reuse an open issue when it covers the work. If there is no match, [open an issue](https://github.com/yusufduman78/mutantpilot/issues/new/choose) with a goal and a clear way to tell when it is done. Related small fixes can share an issue and PR.
2. Create a branch from `main`. A name like `docs/42-research-notes` helps teammates find the issue.
3. Open a pull request against `main` and request review from one teammate with write access. Say what changed, how you checked it, and what is still open. Use `Closes #42` if merging completes the issue or `Refs #42` if work remains.

## Review and merge

- `main` requires a pull request, one approval from a teammate with write access who did not author the PR, and all review conversations resolved.
- If a PR you are reviewing gets new commits or a new review request, check the latest changes and post your approval or the remaining fixes on the PR.
- After approval, anyone with write access may merge once GitHub shows the requirements are met. Resolve review feedback on the PR so the team can see what changed.

The team accounts are `@yusufduman78`, `@ahmetemircoskun`, and `@isobed18`. Request one available teammate with active write access.

## AI contributions

- Start the body of every agent-authored issue, PR, comment, or review with `[YZ: Tool / Model]`. When the exact model is unknown, use the tool name or known model family, for example `[YZ: Codex]`.
- If you open a PR under your own name with AI assistance, identify the tool and describe what it contributed in the PR. Agents follow [AGENTS.md](AGENTS.md) for review and merge tasks.

## Research and technical decisions

Keep brief findings in the issue when that is enough. Use the [research note template](docs/research/TEMPLATE.md) when the sources, method, or results need a record the team can refer to later. Discuss changes to the project direction or architecture in an issue and capture the agreed choice using the [decision template](docs/decisions/TEMPLATE.md).
