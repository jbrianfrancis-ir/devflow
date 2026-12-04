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
- quick 015: flow-prober is a WRITE role (scratch-rooted)
- quick 016: prober's scratch guarantee is codex-only (no claude flag confines
  writes without removing Bash) — docs say so per peer. Forbidden-regex scan is
  diff-scoped; repo-wide history scanning belongs in CI, not a per-commit hook
- quick 019/022: plan size/count is never a revision issue or a reason to
  split (one plan per phase default; split only for plan-format.md's three
  reasons; lite cap 16KB via R8; project-wide plan guard removed in 022);
  tests default to none without a `protects:` line (test-policy.md Default 0)

## Blockers
- none

## Session
Stopped: quick 022 done on flow/plan-warnings-cleanup
Resume: open PR, run CI, human owns the merge
