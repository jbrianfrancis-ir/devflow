<!-- .planning/quick/017-SUMMARY.md — cap 1.5KB. Frontmatter first: others read only frontmatter. -->
---
plan: 01
status: complete
agent: executor/claude/claude-sonnet-5
commits: [9ed8613, feff958, e2a0b44]
deviations: []
human_checks:
  - "Orca sidebar following a Claude-approved EnterWorktree move is untested here; verify
    once in a real Orca session (conventions.md already says so)."
deferred:
  - "test_flow_hooks.py SecretScanGuardTests (2 tests): fail on this host only — its git()
    helper doesn't isolate GIT_CONFIG_GLOBAL, so ~/.config/git/ignore (lists .env) makes
    `git add .env` fail. Pre-existing, unrelated to this plan."
---
New `plugins/devflow/scripts/flow-orca.py` (stdlib) detects an Orca-managed primary
checkout and cuts `flow/<slug>` through `orca worktree create` instead of
`git checkout -b`, translating its UNC WSL path and copying `.worktreeinclude`
matches as a backstop, by name only. 20 tests, all green; falsify (UNC
translation disabled) correctly broke the UNC test, reverted clean.
`conventions.md` gets one `## Orca worktrees` section; flow-new, flow-execute,
flow-harden and flow-quick each point at it, flow-new's in-place
`git checkout -b flow/<project-slug> <base>` kept verbatim. docs/parallel-work.md,
README and `changes/orca-worktree.md` (bump: minor) round it out. Full smoke:
validate-plugin, check-links, site/build --check, budget-count --check all green;
unittest discover 613 tests, 2 pre-existing unrelated errors (see deferred).
