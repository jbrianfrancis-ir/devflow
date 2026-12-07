<!-- .planning/quick/024-SUMMARY.md -->
---
plan: quick-024-01
status: complete
agent: executor/claude/sonnet
commits: [97865c8, 0cec1d1, 2b309c2, dcd1e3f]
deviations: []
human_checks: []
deferred: []
---
Wired the six over-planning cuts in prompt text only (edits inside existing
lines; no plugins/devflow/ file gained a line). flow-plan skips planner and
checker for small/doc-only/`--gaps` work, caps checker spawns at 2 in every
tier with inline mechanical fixes; plans with a SUMMARY are frozen history
for flow-plan, the checker, and the verifier; checker returns collapsed to
one line, blocking/security only, no nits; flow-execute routes rare gaps
(likelihood x severity < 5) to TODOS.md, one `--gaps` wave per phase;
flow-planner's size rule is an advisory 12 KB target; flow-next/flow-plan set
a missing `tier` once.

`budget-count.sh`: prompt_lines 3478 -> 3474. Tier: behavior. Full lint.yml,
all exit 0: validate-plugin.py OK; `unittest discover -s tests` 647 tests OK
(skipped=2); check-links.py 0 failures/374 refs; site/build.py --check up to
date; budget-count.sh --check within caps; check-change-fragment.py
origin/main 0 failures; next-release.py previews 0.68.0 -> 0.69.0 (minor).
