<!-- .planning/STATE.md — cap 1.5KB. Rewrite sections in place; never append. -->
# State

## Position
Phase: none active | Status: PR #104 open — quick 024
Last: PR https://github.com/jbrianfrancis-ir/devflow/pull/104
Next: /flow-ci; human owns the merge

## Gate
none

## Run
Iteration: 2 | Started: 2026-08-27T18:54Z | Repeats: 0
Signature: rule8:phase04:plans4/4:verifverified

## Decisions
- init: no deploy surface (D-06); link checker stdlib-only (D-04)
- 2026-09-08: main protected (validate+PR required, admin bypass kept)
- quick 014: falsify negative controls bind plan-format.md; external state is
  a cache, not evidence (quick 011)
- quick 015: flow-prober is a WRITE role (scratch-rooted)
- quick 016: prober scratch guarantee is codex-only (docs say so per peer);
  Forbidden-regex scan is diff-scoped; repo-wide scans belong in CI
- quick 019/022/024: plan size/count is never a revision issue or split
  reason (12KB planner target is advisory only; lite cap 16KB via R8);
  tests default to none without a `protects:` line (test-policy.md Default 0)
- quick 024: checker [blocking]/[security] only, max 2 spawns; executed
  plans frozen; small/gap work -> /flow-quick; one gap wave
- quick 023: skill description budget (300/6000 chars) and agent model tiers
  are enforced in validate-plugin.py, not hosts.md prose

## Blockers
- none

## Session
Stopped: PR #104 opened
Resume: /flow-ci; human owns the merge
