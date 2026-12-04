<!-- .planning/phases/NN-slug/VERIFICATION.md — cap 2KB. With `usage_report` on, the orchestrator writes this file with `scripts/flow-usage.py record --content`, which adds the verifier's `usage:` line and keeps earlier ones (references/usage-report.md). -->
---
phase: NN-slug
status: pass                # pass | gaps | human_needed
smoke: pass                 # pass | fail | undeclared — end-to-end gate, every phase
gaps: []                    # one line each
unverified: []              # backstop truths that abstained — non-inferable, need a held-out test
---

## Smoke
`{command run verbatim from ARCHITECTURE.md ## Smoke}` → {1–3 key output lines} → {result vs the declared pass condition}
<!-- Output lines: never a secret, token or connection string (e.g. a dashboard login URL with `?t=`).
     fail → a gap, even if every truth below VERIFIED; note if the evidence points at an earlier phase.
     undeclared → a human check asking for one; never an invented command. -->

## Truths
| must_have truth | result | evidence |
|-----------------|--------|----------|
| {behavior} | VERIFIED / GAP / HUMAN | {`command` → "1–3 key output lines" → result @ {short-sha}, or code trace (no output)} |
| {behavior} | VERIFIED (coincidental-reliance) | {evidence} — holds only because {the accident} |
| {non-inferable behavior} | HUMAN (non-inferable) | spec doesn't settle this; nothing pins it down |
<!-- Evidence is frozen at the phase commit. Later phases may delete or replace the tests used here; that does not reopen this phase. -->
<!-- A VERIFIED command proof quotes 1–3 key output lines (e.g. "Ran 412 tests … OK"). One line per cell, joined with ` / `, `|` escaped as `\|`. The file's 2KB cap wins: when space is short, one line per truth. A lite-tier truth verified on the executor's run cites the SHA with no output. Never paste a secret, token or connection string — file, line and pattern class only (conventions.md secret scan). -->

## Human checks
- [ ] {batched item} — how: {what the user should do/see}
- [ ] {backstop truth} — decide the rule, then write a test that fixes it (or state it in REQUIREMENTS so it becomes inferable)

## Learnings
- {≤3 bullets: only what future phases must know}
