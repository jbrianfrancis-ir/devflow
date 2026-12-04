---
plan: quick-019
status: complete
agent: executor/claude/sonnet
commits: [bcfd260, 33b5130, d7dd175, 9157824, b1667f5]
deviations: []
human_checks: []
deferred: []
---
Originally quick 017 on PR #98; renumbered after a collision with Orca worktree support.
T1: dropped the 4KB target/split signals; one plan per phase default, checker flags
over-split. T2: LITE_MAX_BYTES->16384, GUARD_MAX_PLANS->20, GUARD_MAX_SMALL_PHASES->4,
guard line is INFO not WARN; both test modules green. T3: test-policy.md leads with
Default 0 (no new test without a protects line); <falsify>, reviewer, triager and the
fix-step skills narrowed to protected categories/real defects (file held at 76 lines).
T4: test-policy.md wired into planner/checker/verifier prompts and agents; new
tests/test_test_policy_wiring.py guards all 11 sites. T5: fragment added; full lint.yml
green (594 tests, same 2 pre-existing .env-gitignore errors as the 593/2 baseline;
budget prompt_lines 3454 < 3455; check-change-fragment and next-release.py OK). Each
task's falsify mutation broke its verify, then was reverted and confirmed clean.

Tier correction (review r1): T2 (lint CLI output and thresholds change) and T4 (adds a
test file) are `Tier: behavior`, not small. The full suite ran in T5, so only the record
was wrong, not the proof. r1 also restored the must-not-regress `<falsify>` trigger (an
earlier phase's truth) and added two wiring rows, so the guard test now covers 13 sites.
