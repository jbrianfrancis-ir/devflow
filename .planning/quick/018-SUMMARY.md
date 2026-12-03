---
plan: quick-018
status: complete
agent: executor/native/sonnet
commits: [a5bd464, d849397, 1b40b76]
deviations: []
human_checks: []
deferred: []
---
`flow-land.py wave-end` now flags only `flow-task/*` worktrees/branches or ones registered
with the new `register` subcommand; Orca/human/other-tool worktrees and branches are ignored.
Older wave state (no `wave_worktrees`/`wave_branches`) falls back to `flow-task/*` naming.
`leak_findings` gained `planning_moves_ok`, used only by `wave-end`, to tolerate a HEAD move
whose only content is a `.planning/`-only commit made before the close; `leak-check` and
`land` stay strict. flow-execute SKILL.md and conventions.md wording updated to match; a
new `changes/wave-end-foreign-worktrees.md` fragment (bump: patch) ships the note.

Pre-fix run of the new tests against the unchanged script: 5 failures + 13 errors (13 errors
were `register`-subcommand-missing JSON parse failures in `RegisterTest` and the three
`test_fails_on_a_registered_*` tests, plus a test-harness `git mv` fix unrelated to the
behavior under test). Failing tests: `test_ignores_a_foreign_orca_worktree`,
`test_ignores_an_unregistered_foreign_branch`, `test_old_state_ignores_foreign_worktrees`,
`test_a_planning_only_commit_before_close_is_recoverable`,
`test_a_planning_only_commit_with_a_foreign_worktree_removed`.

Falsify plants (never committed, all reverted and confirmed byte-identical before real
verify): (1) restored `extra = sorted(set(worktrees(repo)) - set(state["worktrees"]))` in
`cmd_wave_end` → `test_ignores_a_foreign_orca_worktree` failed. (2) dropped the
`startswith(TASK_PREFIX)` worktree clause → `test_old_state_still_fails_on_a_task_worktree`
errored (StopIteration, no leftover-worktree finding). (3) passed `planning_moves_ok=True`
from `cmd_leak_check` → `test_a_planning_only_commit_before_close_is_recoverable`'s
leak-check assertion failed (0 != 1). Task 3's falsify (fragment moved out of `changes/`)
required a temporary commit since `check-change-fragment.py` diffs committed history, not
the working tree; confirmed FAIL, then `git reset --hard HEAD~1` undid it exactly.
