---
plan: 025-01
status: complete
agent: executor/claude/sonnet
commits: [d1a44eb, eb2aba3, 92b6f4f]
deviations: []
human_checks: []
deferred: []
---
`check_testdb` (S1-TESTDB) now matches `safety-checks.md`: on
`special-projects.database.windows.net`, an isolated per-run database (test-ish
token + run-unique id, or a placeholder) passes; a prod-/live-/shared-named or
missing database there is still flagged, naming the database. Other remote
hosts, including a look-alike host, keep the unchanged "is not local or a
container" message. No connection string or password is ever printed.
Tier: behavior (defect fix). Tests: `python3 -m unittest discover -s tests`
(650 tests, OK, skipped=2), targeted `python3 -m unittest tests.test_flow_safety_audit -v`
(9 tests, OK) run before and after the falsify, plus the falsify negative
control below. Doc/code mismatch found and fixed: safety-checks.md's S1
prose already documented the SP exception (PR #105) but the script did not
implement it.
