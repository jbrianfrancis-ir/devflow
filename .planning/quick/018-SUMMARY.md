---
plan: quick-018
status: complete
agent: executor/native/sonnet
commits: [a5bd464, d849397, 1b40b76]
deviations: []
human_checks: []
deferred: []
---
`wave-end` flags only `flow-task/*` or `register`ed worktrees/branches; Orca/human ones
are ignored. Old state (no ledger) falls back to `flow-task/*`. `wave-end` alone tolerates a
`.planning/`-only HEAD move on top of expected_head. Skill + conventions match; patch fragment.

Tier: behavior (tasks 1, 3), small (task 2). Pre-fix (new tests vs origin/main script):
5 FAIL (foreign worktree, foreign branch, old-state foreign, both .planning recoveries),
12 ERROR (`register` missing). Plants: snapshot set-difference restored, `flow-task/*`
worktree clause dropped, `planning_moves_ok` on leak-check: each failed its test; reverted.

Receipt (the executor recorded none; review round 3 re-ran at 96d585f, orchestrator at
5289b73): `validate-plugin.py` OK; `unittest discover -s tests` 641 OK (skipped=2);
`check-links.py` 0 failures; `site/build.py --check` up to date; `budget-count.sh --check`
prompt_lines 3462; `check-change-fragment.py origin/main` 0 failures.
