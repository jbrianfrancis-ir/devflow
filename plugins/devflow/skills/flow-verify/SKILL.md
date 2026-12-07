---
name: flow-verify
description: Re-verify an executed phase against its must_haves and walk the user through batched human checks. Args - phase number. Use standalone after changes, or when /flow-execute ended with human checks pending.
---

# flow-verify

**Host setup**: resolve `devflow_root` and follow `{devflow_root}/references/hosts.md` before doing anything else.

**Agent provider**: accept `--provider native|claude|codex`. Resolve and dispatch every role in this run exactly as `{devflow_root}/references/hosts.md` specifies. The selected provider applies to all delegated roles unless this skill explicitly calls an external consultation engine. A missing or failed peer is fail-closed; report `FLOW: BLOCKED` with remediation and never fall back silently.

Context rules: read `.planning/STATE.md` first; paths not contents; frontmatter-only reads.

**Pre-flight**: phase dir exists with at least one SUMMARY. Otherwise point to `/flow-execute N`.

1. Spawn `flow-verifier` with: the phase dir, `{devflow_root}/references/verification.md`, `{devflow_root}/references/test-policy.md`, `{devflow_root}/templates/verification.md`, and `.planning/ARCHITECTURE.md` when present (it carries the `## Smoke` command the verifier must run as the end-to-end gate), and say whether `config.json` `tier` is lite. It is read-only: write the `VERIFICATION.md` content it returns into the phase dir, replacing any previous one (note its `status:` first) — with `usage_report` on, save it outside the repo and write it with `python3 {devflow_root}/scripts/flow-usage.py record --file <phase dir>/VERIFICATION.md --content <saved> --record '<json>'` instead (`{devflow_root}/references/usage-report.md`), which carries the previous VERIFICATION.md's records forward: this verifier is their next `n`.
2. Present results: status, truths table summary, gaps.

2a. **New service?** If the phase's diff adds a compute resource to the AppHost (`AddProject`, `AddDotnetProject`, `AddDockerfile`, `AddContainer` for app code, `AddNextJsApp`, `AddJavaScriptApp`, `AddNodeApp`, `AddViteApp`) or a new project calling `AddServiceDefaults`, invoke `telemetry-readiness --scope code --services <the new ones>` with the host skill mechanism. A BLOCK-severity failure on a service this phase added is a verification gap, closed in this phase like any other. Skip on a `deploy.tool: null` project — there is nothing to instrument for.

3. **Human checks**: walk the user through the batched list one item at a time (what to do, what they should see); record pass/fail in VERIFICATION.md. Failures become gaps.
4. Route: gaps → `/flow-execute` step 4's cutoff, one-wave cap and `[REPEAT]` GATE first, then STATE Blockers + `Next: /flow-plan N --gaps`; all pass → ROADMAP row verified, STATE updated (Next: next unplanned phase, or — when all phases verify — `/flow-harden`, except on a deploy-N/A project (`deploy.tool: null`) where it is `/flow-pr`, since routing skips the deploy chain entirely; see autonomy.md). On pass, run the **librarian** pass exactly as `/flow-execute` step 4b specifies (structural drift since `codebase/MAP.md`'s `mapped_sha` → spawn `flow-mapper` in drift mode; fail closed to `map: not refreshed ({why})` rather than advancing the date) — a phase verified through this path leaves the map just as stale as one verified through `/flow-execute`. Commit docs if commit_docs: `chore(flow): phase NN verified`; prepend a `.planning/JOURNAL.md` line (format `{devflow_root}/templates/journal.md`; create if missing).

End with the status line per `{devflow_root}/references/autonomy.md` — pass: `FLOW: CONTINUE | phase N verified | next: {next command}`; gaps: `CONTINUE` toward `--gaps` (`GATE` when capped or `[REPEAT]`); human checks pending: `GATE`.
