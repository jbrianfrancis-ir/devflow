---
plan: quick-021            # originally quick-020 (commit trailers say quick-020); renumbered after #97
status: complete
agent: executor/claude/sonnet
commits: [53c75f4, d8e0844, 9ca3224, 6666d47, 736855a]
deviations: []
human_checks: []
deferred: []
---
Landed the four Hallie-talk follow-ups as prompt/template text only. `/flow-audit` gains
pass 8 CI-parity (default + `--drift`, `CI does not catch smoke`/`CI does not catch`) and
`/flow-ci` runs it as a post-classify gate; `architecture.md` Smoke gets a CI bullet.
`templates/verification.md`, `references/verification.md` and `flow-verifier.md` all now
require 1-3 key output lines on a VERIFIED proof, with the never-echo-a-secret rule
restated at each spot. `--drift` adds report-only X6 (model-era instruction smells);
frontmatter description and `site/public` updated to match. Ten files plus the shared
CLAUDE.md/AGENTS.md/agent-pointer.md block drop the "never open `.env*`" prose in favor of
"reading/editing is fine, never commit or echo a value" — scanners (flow-docs-audit.py,
flow-safety-audit.py, flow-audit D5/S3, secret-scan-guard.py) untouched.

Verify evidence (all exit 0): `rg "CI does not catch"` + `rg "runs in CI..."` +
`budget-count.sh --check` (prompt_lines 3461→3465); the three verification files all hit
`1–3 key output|lines`; `rg X6` + site build clean; the `.env` negative-grep + `cmp
CLAUDE.md AGENTS.md` + `PointerBlockTest`/`RootPointerFilesTest` ("Ran 3 tests ... OK");
full-suite run: `python3 -m unittest discover -s tests` → "Ran 642 tests in 68.967s / OK
(skipped=2)"; `check-links.py` → "0 failures, 371 references checked";
`check-change-fragment.py origin/main` → "0 failure(s)"; `next-release.py` → "0.65.0 ->
0.66.0" after rebase onto a9450ad (minor, matches the fragment's `bump: minor`).
