---
plan: quick-022
status: complete
agent: executor/claude/sonnet
commits: [13ad68e, c026aa9, 5d74d3b]
deviations: []
human_checks: []
deferred: []
---
Removed the plan-count guard: `flow-plan-lint.py` loses `plan_count()`, `GUARD_MAX_*`,
`--plan-count`/`--adding`, its docstring paragraph (R8/`read_config` untouched);
`/flow-plan` step 3 no longer runs it. `plan-format.md` drops the size-based "Split
signals" paragraph — the split rule now lives once, on line 3. Removed
`test_one_off_routing.py`'s guard tests (fixtures/imports too); the one-off routing test
is untouched. Closed the moot TODOS.md item. Added the minor-bump fragment.

Verify: must_haves grep — no output, exit 1. `LITE_MAX_BYTES = 16384` hits line 361; R8/
`read_config` byte-unchanged (the one diff hit is inside the deleted `plan_count()`).
Throwaway repo, 21 plans/2 phases (unique files per plan, avoids R5): lint → "0 findings,
11 plans linted, 0 skipped", exit 0, no "plan-count" text; `--plan-count` → "unrecognized
arguments", exit 2. `unittest discover -s tests -v` → "Ran 641 tests in 79.220s / OK
(skipped=2)". validate-plugin/check-links (372 refs)/budget-count/site build --check all
exit 0. `next-release.py` → "0.66.0 -> 0.67.0".
