<!-- .planning/STATE.md — cap 1.5KB. Rewrite sections in place; never append. -->
# State

## Position
Phase: none active | Status: complete — quick 022 (plan warnings cleanup) done
Last: quick 022 committed on flow/plan-warnings-cleanup
Next: open PR; human owns the merge

## Gate
none

## Run
Iteration: 2 | Started: 2026-08-27T18:54Z | Repeats: 0
Signature: rule8:phase04:plans4/4:verifverified

## Decisions
- init: no deployable surface (D-06); link checker stdlib-only (D-04)
- 2026-09-08: main protected — validate+PR required, admin bypass kept
- quick 014: falsify negative controls bind plan-format.md; external state is
  a cache, not evidence (quick 011)
- quick 015: flow-prober is a WRITE role (scratch-rooted); 4KB cap is now a
  SOFT target — never loop or trim to meet it, split with flow-split-plan.py
- quick 016: prober's scratch guarantee is codex-only (no claude flag confines
  writes without removing Bash) — docs say so per peer. Forbidden-regex scan is
  diff-scoped; repo-wide history scanning belongs in CI, not a per-commit hook
- quick 019: plan size/count is never a revision issue (one plan per phase
  default, lite cap 16KB, plan-count guard informational); tests default to
  none without a `protects:` line (test-policy.md Default 0)
- quick 022: plan-count guard + split-signals list removed; split only per
  plan-format.md line 3; R8 lite cap unchanged

## Blockers
- none

## Session
Stopped: quick 022 done on flow/plan-warnings-cleanup
Resume: open PR, run CI, human owns the merge
