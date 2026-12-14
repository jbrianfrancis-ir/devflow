---
plan: 026-01
status: complete
agent: executor/claude/sonnet
commits: [57b4599, fa0c0f6, e317619, c83e6b5, 589f390]
deviations: []
human_checks: []
deferred: []
---
Added the opt-in doorbell: `plugins/devflow/scripts/flow-doorbell.py` (stdlib-only) POSTs
`pr_ready`/`ci_green` events to a webhook read from `~/.config/grok-doorbell/`, deduped by
idem and capped at 10 ci_green/ET-day and 3/PR; always exits 0; the log doubles as state.
Wired into `flow-pr` (new step 8) and `flow-ci` (step 5), README "Doorbell (optional)"
section, and `changes/flow-pr-doorbell.md` (bump: minor).

Tier: behavior. `tests/test_flow_doorbell.py` (18 cases, subprocess + stub HTTP server).
All 7 CI-mirror commands green: validate-plugin.py OK; `unittest discover -s tests -v`
Ran 668, OK (skipped=2); check-links.py "0 failures, 376 references checked";
site/build.py --check "up to date" (no rebuild needed); budget-count.sh --check
prompt_lines 3486/4548 (no OVER BUDGET); check-change-fragment.py origin/main "bump
minor", "0 failure(s)"; next-release.py "0.70.1 -> 0.71.0".

Revert proof: (a) stubbing flow-doorbell.py to `sys.exit(0)` -> `FAILED (failures=9,
errors=7)` (after 589f390, which made the leak test prove its paths ran: `FAILED
(failures=10, errors=7)`); (b) deleting the doorbell sentence from both SKILL.md files ->
`test_skills_are_wired_to_the_sender` FAILS: "'flow-doorbell.py pr_ready' not found in
...". Both reverted via `git checkout --`; tree clean, suite OK again before continuing.
