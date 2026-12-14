<!-- Rolled over from .planning/JOURNAL.md when it exceeded its 2KB cap.
Append-only, chronological (oldest first), uncapped. Never dropped, only moved. -->
# Journal — 2026
- 2026-08-17 | /flow-new | initialized docs-restructure project — 4 phases, 12 REQs, 1 open marker (REQ-12); codebase mapped | CONTINUE
- 2026-08-17 | /flow-plan 1 | phase 1 planned — 3 plans, waves 1→3; check PASS round 3 (R5 scope defect caught, would have unchecked 10 real refs) | CONTINUE
- 2026-08-17 | /flow-execute 1 | phase 1 executed — 3 plans, 6 commits, scope conformance exact; smoke pass; 2 human checks open (anchor backstop, PR-only CI check) | GATE
- 2026-08-18 | /flow-execute 1 | phase 1 VERIFIED — anchor backstop abstention accepted (D-12); CI check carried to PR; map refreshed | GATE
- 2026-08-18 | /flow-pr | PR #20 opened — https://github.com/jbrianfrancis-ir/devflow/pull/20 — 3 review rounds, 9 blocking fixed, 92 tests | CONTINUE
- 2026-08-18 | /flow-pr | ARCHITECTURE.md link-checking contract reconciled (D-13); PR #20 green, awaiting merge | GATE
- 2026-08-18 | merge | phase 1 MERGED via PR #20 — link safety net live in CI; branch cut for phase 2 | CONTINUE
- 2026-08-18 | /flow-plan 2 | phase 2 planned — 5 plans, serial waves; 10 check issues fixed incl. 2 fail-open guards; REQ-12b corrected (D-17) | CONTINUE
- 2026-08-18 | /flow-execute 2 | phase 2 VERIFIED — 5 plans, 11 commits, 0 deviations; README 167→61 lines, 9 docs pages, coverage 162→179 | CONTINUE
- 2026-08-18 | /flow-plan 3 | phase 3 planned — 4 plans, serial; 9 check issues fixed across 2 rounds, incl. a blob-unreachable fail-open | CONTINUE
- 2026-08-18 | phase 3+4 | README rebuilt (6 sections, 81 lines); 3 stale refs repointed; content audit clean. Phase 4 done as ad-hoc, not a planned phase | CONTINUE
- 2026-08-19 | SC-04 | human read-through PASS — final success criterion met; docs-restructure milestone COMPLETE (v0.14.1 released) | DONE
- 2026-08-23 | /flow-pr | PR #28 opened (github.com/jbrianfrancis-ir/devflow/pull/28) — 15 commits, v0.15.0. 4 review rounds / 5 lenses / 13 blocking; /flow-handsoff + its validator reverted after findings rose 3→4→6 (D-21 approved then reversed) | CONTINUE
- 2026-08-23 | /flow-pr | PR #29 opened (github.com/jbrianfrancis-ir/devflow/pull/29) — v0.16.0, build-staleness reporting; 3 lenses, 3 blocking (2 board-killing crashes, 1 machine-dependent test) all fixed | CONTINUE
- 2026-08-27 | /flow-pr | PR #31 opened (github.com/jbrianfrancis-ir/devflow/pull/31) — quick 010, flow-pr's PR gate now pauses only for autonomous runs, not direct invocation | CONTINUE
- 2026-08-27 | /flow-pr | PR #30 opened (github.com/jbrianfrancis-ir/devflow/pull/30) — /flow-hooks skill (base-branch/protected-paths/secret-scan guards), v0.17.0; 3 review rounds, 6 blocking (all live-verified bypasses) fixed | CONTINUE
- 2026-08-27 | quick 011 | PRs #30 and #31 merged to main (16:28-16:29Z); STATE.md had
  asserted both open with a live rule-10 gate — the stale-external-state defect quick 011 fixes | CONTINUE
- 2026-08-27 | /flow-pr | PR #32 opened (github.com/jbrianfrancis-ir/devflow/pull/32) — quick 011, v0.18.0; external state is a cache, plus 'observation answers a fact, never an authorization' after a blocking finding on self-clearing release gates | CONTINUE
- 2026-09-01 | /flow-pr | PR #33 opened (github.com/jbrianfrancis-ir/devflow/pull/33) — quick 012,
  /flow-triage skill (incoming PR pre-screening), v0.19.0; 1 blocking (gh JSON field) fixed pre-push | CONTINUE
- 2026-09-04 | /flow-pr | PR #36 opened (github.com/jbrianfrancis-ir/devflow/pull/36) — release
  0.20.0 (covers #34/#35, which merged untagged) + a CI gate failing any PR that changes
  plugins/devflow/** without a bump; 3 review rounds found 3 fail-opens in the gate itself,
  2 blocking, each raised by 2 lenses independently | CONTINUE
- 2026-09-08 | /flow-ci | PR #36 found already merged (e665a01, 2026-09-04) — `validate` green,
  zero review threads, nothing to fix; milestone 'Documentation Restructure' complete. Live check
  showed main still has no branch protection or rulesets, so the version-bump gate #36 shipped
  reports without enforcing — the gate merging deferred is still open | GATE
- 2026-09-08 | /flow-ci | main protected (human decision, option 1): `validate` required,
  PR required at 0 approvals (1 would deadlock a solo repo), admin bypass kept, strict=false.
  #36's version-bump gate now blocks the merge path; an admin push still bypasses it | CONTINUE
- 2026-09-08 | /flow-quick | quick 013 (v0.21.0): ARCHITECTURE gains `## CI gates` — which gates must
  hold, that the version gate is PR-only, and that admins bypass — replacing the false "the standing
  CI gate" claim; template stack examples → .NET 10 / C# 14 with the feed rule generalized to the
  whole table. Smoke green; version gate verified locally against origin/main | CONTINUE
- 2026-09-08 | /flow-pr | PR #37 opened (github.com/jbrianfrancis-ir/devflow/pull/37) — quick 013,
  v0.21.0; 2 rounds x 3 lenses, 1 blocking fixed (ARCHITECTURE claimed 'direct pushes are closed
  off' while enforce_admins is false — caught by 2 lenses), round 2 clean | CONTINUE
- 2026-09-10 | /flow-pr | PR #38 opened: False Green R1-R9 + secret-scan fail-open, v0.23.0, 3 review rounds / 14 blocking closed | https://github.com/jbrianfrancis-ir/devflow/pull/38
- 2026-12-02 | /flow-quick | 017 Orca worktree support executed (flow-orca.py + 4 skills + docs); live: detect/create/reuse ran green inside a real Orca terminal; sidebar-follow untested | flow/orca-worktree
- 2026-12-01 | /flow-pr | quick 019 (originally 017) -> PR #98 https://github.com/jbrianfrancis-ir/devflow/pull/98, r1 1 blocking fixed, r2 0 blocking | CONTINUE
