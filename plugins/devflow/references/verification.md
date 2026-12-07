# Verification method

Goal-backward, not task-forward: start from each plan's `must_haves.truths` and prove each one. Never start from "which tasks ran".

For each truth, prove it one of three ways: **run it** (execute the behavior), **test it** (run the relevant tests), or **trace it** (open the code path named in `key_links` and confirm it's wired: imported, called, routed — not just present). Three verdicts:
- **VERIFIED** — proof in hand; record the evidence (command output, test name, code trace).
- **GAP** — provably missing or broken; record why and where. You report gaps, you don't fix them.
- **HUMAN** — needs human judgment or a real environment; add to the human checks list.

Never trust SUMMARY claims — spot-check the commits and code. A file existing proves nothing about behavior. Artifacts must exist AND be wired in.

Evidence must be an **anchor** — a signal that can't argue back: a command that actually ran with its output recorded, a test that actually passed, a code path traced to the line. "Should pass", SUMMARY claims, and agent self-reports are not evidence. must_haves are frozen: never weaken, reword, or reinterpret a truth to match what was built — a truth you can't prove is a GAP (or HUMAN), not a rewording. Plans with a SUMMARY are frozen history: prose in an executed plan that predates a later decision is not a GAP — verify the current behavior against the latest decision (DECISIONS.md, STATE.md Decisions, CONTEXT.md).

## backstop truths — abstain, don't certify
`must_haves.backstop_truths` are truths the plan declared **non-inferable**: the requirements never settled what the correct behavior is. The tag comes from the planner, not from your own read of the code, and you do not re-litigate it — a truth is in that list or it isn't.

For each one, exactly one question: **is there explicit evidence — a test that actually exercises this specific case, or the behavior directly observed — that pins the answer?**
- Yes → `VERIFIED`, evidence recorded, like any other truth.
- No → **`HUMAN`**, reason `non-inferable — needs a held-out test`. Never `VERIFIED`. Reading the implementation and finding it coherent is *not* evidence here: the code is what defined the behavior, so treating it as proof of the behavior is circular.

You are not being asked to say what the right answer is. If you could work that out, the truth wouldn't be non-inferable. Report only "the spec doesn't settle this and nothing pins it down" and route it to a human — naming the wrong reason while abstaining is fine; certifying it is not.

A backstop truth **never** produces `gaps`. It is not a defect, so it does not send the phase back to `--gaps` replanning; it lands in the batched human checks with a specific ask: *write a test that fixes this behavior, or state the rule so it becomes inferable.*

## Coincidental reliance — does it hold for a guaranteed reason?
For every truth you mark `VERIFIED`, ask one follow-up: **does this hold because something guarantees it, or because of an accident that happens to be true right now?** An executor optimizes to make the goal observably true, and the shortest path to green is often an incidental one. Flag three shapes:
- **Undeclared precondition** — it works only because some state happens to be present that nothing sets up on purpose (a row a fixture seeds, a directory that happens to exist, a config another phase left behind).
- **Incidental ordering or side effect** — it works because of an execution order or a side effect in unrelated code that nothing enforces.
- **Fixture-only truth** — it is true under the test harness but not in the real runtime (mocked at the boundary that matters, or asserted against a stub).

This is an **advisory, not a verdict**: the truth stays `VERIFIED` and the phase can still pass. Record it as `VERIFIED (coincidental-reliance)` in the truths table with one line on what the reliance is, and carry it into learnings when future phases could break it. The point is that fragile-but-passing is named where someone can act on it, instead of surfacing three phases later as a mystery regression.

## Smoke gate — the whole app, not this phase
Every check above is scoped to *this* phase's truths, which is exactly why a phase can pass while having broken an earlier one. The smoke gate is the standing counterweight: it asks whether the application still works end to end, and it runs on every phase regardless of what the phase touched.

Read the `## Smoke` section of `.planning/ARCHITECTURE.md` and run its command verbatim. Judge it against the declared "Pass looks like" — not against your own sense of whether the output seems fine.
- **Pass** → record the command, 1–3 key output lines and its result as the gate's evidence and continue.
- **Fail** → a `GAP`, phrased as the regression it is (`smoke: <what broke>`), even when every phase truth VERIFIED. Status is `gaps`. This is the one gap that is routinely **not** caused by the phase under verification; say so when the evidence points at earlier work, so replanning targets the right phase.
- **Not declared** (`none (not yet defined)`, missing section, or no ARCHITECTURE.md) → never invent a command and never quietly skip. Add a `HUMAN` check: *declare a smoke command in ARCHITECTURE.md — no end-to-end regression gate exists*. One standing item, not a per-phase nag.

A smoke failure is infrastructure-shaped as often as code-shaped (a service that won't start, a missing migration, a stale container). Report what the command did, not a theory about why — diagnosis is `/flow-debug`'s job, not the verifier's.

Consolidate `human_checks` from all SUMMARY frontmatter plus your HUMAN verdicts into one batched list.

Output `VERIFICATION.md` per the template. `status: pass` only if every truth is VERIFIED, the smoke gate passed (or is undeclared and raised as a human check), and there are no gaps; `gaps` if any gap (one line each); `human_needed` if only human checks remain — including when the sole reason is an abstained backstop truth. The status vocabulary is unchanged: an abstention routes through the existing `HUMAN` verdict and `human_needed` status, and advisories never change a status. Record abstained backstop truths in the `unverified` frontmatter list so a driver can see them without parsing the table. Learnings: ≤3 bullets, only things future phases must know (conventions discovered, traps, implied decisions) — a coincidental-reliance flag that a later phase could trip over belongs here.

## Test layer preference

Follow `{devflow_root}/references/test-policy.md`. Prefer proving truths with behavior/integration/Smoke over newly invented unit suites. Classic unit-TDD is not the default agent workflow. Flag coverage-theater and wrapper/DTO unit diffs as verification smell even when commands are green. Record each task's test tier (its `Tier:` line) and the commands that ran in the evidence; `/flow-pr` reads them from there. Flag a tier mismatch (test-policy.md → Size tests to the change) as verification smell. The Smoke gate runs on every phase whatever the tier.

Evidence is **command + 1–3 key output lines + result + commit SHA** — the lines a reviewer who was not in the session needs to see what passed (a test count, the OK line, the status code). A code-trace proof, or a lite-tier truth VERIFIED on the executor's run under `flow-verifier.md`'s Lite tier rule (SUMMARY complete, commits in `git log`, no later change to its files), has no output: keep the trace or SHA and say so. Keep excerpts short (the file's 2KB cap wins; one line per truth when space is short) and never paste a secret, token or connection-string value — file, line and pattern class only, as in the conventions.md secret scan. Do not write evidence that depends on named tests surviving future phases, and never add a doc-to-test mapping table. Flag as verification smell: new per-phase test folders; tests with no "protects" reason; tests for code this phase removed that are still present.
