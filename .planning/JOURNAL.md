<!-- .planning/JOURNAL.md — cap 2KB (~25 lines). Newest first; when over cap, MOVE the oldest lines
to .planning/history/JOURNAL-<YYYY>.md (append, chronological, uncapped) — never drop them.
The cap bounds what loads into context each run; it is not permission to forget.
One line per completed state-changing skill run. Warm-start + audit trail; context repos (docs/blitzos.md) index these lines verbatim. -->
# Journal

- 2026-12-03 | /flow-pr --adversarial | PR #100 opened: wave-end ignores foreign worktrees (quick 018), 1 codex round, 3 should-fix ruled (2 fixed, 1 no-action), 0 accepted as-is | https://github.com/jbrianfrancis-ir/devflow/pull/100
- 2026-12-03 | /flow-quick | 018 wave-end register ledger + flow-task/* rule; .planning-only HEAD move tolerated at wave-end only; STATE after wave-end | fix/wave-end-foreign-worktrees
- 2026-12-02 | /flow-pr --adversarial | PR #99 opened: Orca worktree support (quick 017), 2 codex review rounds, 10+3 rows ruled, 0 accepted as-is | https://github.com/jbrianfrancis-ir/devflow/pull/99
- 2026-12-02 | /flow-quick | 017 Orca worktree support executed (flow-orca.py + 4 skills + docs); live: detect/create/reuse ran green inside a real Orca terminal; sidebar-follow untested | flow/orca-worktree
- 2026-09-10 | /flow-pr | PR #38 opened: False Green R1-R9 + secret-scan fail-open, v0.23.0, 3 review rounds / 14 blocking closed | https://github.com/jbrianfrancis-ir/devflow/pull/38
- 2026-09-08 | /flow-pr | PR #37 opened (github.com/jbrianfrancis-ir/devflow/pull/37) — quick 013,
  v0.21.0; 2 rounds x 3 lenses, 1 blocking fixed (ARCHITECTURE claimed 'direct pushes are closed
  off' while enforce_admins is false — caught by 2 lenses), round 2 clean | CONTINUE
- 2026-09-08 | /flow-quick | quick 013 (v0.21.0): ARCHITECTURE gains `## CI gates` — which gates must
  hold, that the version gate is PR-only, and that admins bypass — replacing the false "the standing
  CI gate" claim; template stack examples → .NET 10 / C# 14 with the feed rule generalized to the
  whole table. Smoke green; version gate verified locally against origin/main | CONTINUE
- 2026-09-08 | /flow-ci | main protected (human decision, option 1): `validate` required,
  PR required at 0 approvals (1 would deadlock a solo repo), admin bypass kept, strict=false.
  #36's version-bump gate now blocks the merge path; an admin push still bypasses it | CONTINUE
