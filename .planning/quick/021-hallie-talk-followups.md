<!-- .planning/quick/021-hallie-talk-followups.md -->
---
phase: quick-021            # originally quick-020 (commit trailers say quick-020); renumbered after #97
plan: 01
wave: 1
depends_on: []
files_modified:
  - plugins/devflow/skills/flow-audit/SKILL.md
  - plugins/devflow/skills/flow-ci/SKILL.md
  - plugins/devflow/templates/architecture.md
  - plugins/devflow/templates/verification.md
  - plugins/devflow/references/verification.md
  - plugins/devflow/agents/flow-verifier.md
  - plugins/devflow/templates/agent-pointer.md
  - CLAUDE.md
  - AGENTS.md
  - plugins/devflow/agents/flow-executor.md
  - plugins/devflow/agents/flow-mapper.md
  - plugins/devflow/skills/flow-new/SKILL.md
  - plugins/devflow/skills/flow-harden/SKILL.md
  - plugins/devflow/skills/flow-workstream/SKILL.md
  - plugins/devflow/references/prod-readiness.md
  - plugins/devflow/references/conventions.md
  - plugins/devflow/templates/audit-export.md
  - docs/execution-model.md
  - changes/hallie-talk-followups.md
files_new:
  - changes/hallie-talk-followups.md
autonomous: true
requirements: [HT-01 CI-parity in /flow-audit + /flow-ci, HT-02 VERIFIED truths record 1-3 output lines, HT-03 X6 model-era pass in --drift, HT-04 no do-not-open .env agent prose; secret scan kept]
must_haves:
  truths:
    - "`rg -n 'CI does not catch' plugins/devflow/skills/flow-audit/SKILL.md plugins/devflow/skills/flow-ci/SKILL.md` hits both files"
    - "templates/verification.md, references/verification.md and agents/flow-verifier.md each require 1-3 key output lines on a VERIFIED command proof, and keep the never-echo-a-secret rule"
    - "`rg -n X6 plugins/devflow/skills/flow-audit/SKILL.md` hits the --drift pass and the frontmatter description mentions the model-era pass"
    - "no do-not-open / never-open `.env` agent instruction remains in CLAUDE.md, AGENTS.md, agent-pointer.md, plugins/devflow/{agents,skills,references}; scanner lines (flow-docs-audit.py, flow-fleet.py, flow-safety-audit.py, flow-audit D5, flow-status --all) are unchanged"
    - "conventions.md secret-scan section and templates/hooks/secret-scan-guard.py are byte-unchanged; no permissions.deny for .env added"
    - "python3 -m unittest discover -s tests -v OK; validate-plugin.py, check-links.py, site/build.py --check, budget-count.sh --check all exit 0; no new tests/*.py"
  artifacts: [changes/hallie-talk-followups.md]
  key_links: ["flow-ci step 1 -> flow-audit Passes 8 (CI-parity)", "flow-audit --drift -> pass 8 + X6"]
---

<objective>
Land four prompt-text items from the Hallie-talk review (pack: /tmp/grokbot/hallie/pack.md, addendum
supersedes base pin; base 6fc66a0): CI-parity, verify output excerpts, X6 model-era pass in
`--drift`, and dropping the "do not open `.env`" agent prose. Prompt/template text only.
</objective>

<context>
- Do NOT touch `.planning/STATE.md`. No new test files, hooks, skills, commands, workflows.
  Never add a `.env` deny rule; never weaken `references/conventions.md` → Secret scan or
  `templates/hooks/secret-scan-guard.py`.
- `tests/test_version_policy.py::PointerBlockTest` + `tests/test_repo_docs.py::RootPointerFilesTest`:
  the DevFlow block in agent-pointer.md must equal the block in CLAUDE.md and AGENTS.md, and the
  two root files must stay byte-identical. Edit all three the same way.
- `tests/test_flow_copilot.py` forbids `.env|secret|credential` only in Copilot-specific text;
  shared text is vendored verbatim. Run the full suite to confirm.
- Budget: `bash scripts/budget-count.sh --check`; prompt_lines 3461 on base. SKILL steps are long
  single lines: extend in place, add as few lines as possible.
- A frontmatter `description` change regenerates the site: if `python3 site/build.py --check`
  fails, run `python3 site/build.py` and commit `site/public` with that task.
- Leave unchanged (scanners/contract readers): `scripts/flow-docs-audit.py`, `scripts/flow-fleet.py`,
  `scripts/flow-safety-audit.py`, flow-audit D5 text, flow-audit S3 + the `--safety` never-report
  line, flow-status `--all` text, `references/oracle.md` (outbound bundle rule), the mapper's
  do-not-copy grep `.env*` exclusion, `docs/status-contract.md`, `docs/blitzos.md`.
</context>

<tasks>
<task type="auto">
  <name>Task 1: CI-parity in /flow-audit (default + --drift), /flow-ci, architecture Smoke line</name>
  <files>plugins/devflow/skills/flow-audit/SKILL.md, plugins/devflow/skills/flow-ci/SKILL.md, plugins/devflow/templates/architecture.md</files>
  <action>
flow-audit SKILL.md:
(a) Context rules sentence "phase artifacts (`*-PLAN.md`, `*-SUMMARY.md`, `VERIFICATION.md`) **frontmatter only**." →
append " (pass 8 also reads `.github/workflows/*` and executed plans' `<verify>` lines)" before the period.
(b) After Passes item 7 add item 8, one line:
`8. **CI-parity.** Local verification can pass while CI never runs the same proof, and then a later PR merges without it. Read `.github/workflows/*` (and a script a workflow step runs, only to find a command), ARCHITECTURE.md `## Smoke`, and the `<verify>` commands of executed plans (a SUMMARY exists). `## Smoke` declares a command and no `pull_request` workflow runs it (or each of its `&&` parts) → `CI does not catch smoke: <command>`. Smoke undeclared → one note, `no end-to-end CI gate exists`; never invent a command. A `<verify>` command that Smoke does not cover and no workflow runs → `CI does not catch: <truth or command>`. Covered means the exact command, or a clearly equivalent one, in a workflow step or a script that step runs — never "CI probably covers this". No `.github/workflows/`, or a file you cannot read → `could-not-check`, never a clean pass. Report only: never write a workflow, and never ask for a new test or workflow file.`
(c) Severity: append to the HIGH line ", `CI does not catch smoke`"; append to the MEDIUM line ", `CI does not catch` a `<verify>` proof"; append to the LOW line " The undeclared-smoke CI note is LOW."
(d) Report routes sentence: before "code-level doubt", insert "CI-parity → add the command to the PR workflow, or the human accepts the gap; ".
(e) `--drift`: after the X5 item (Task 3 adds X6 right after X5), add one line: `**CI-parity** — run pass 8 above as written; `pass` = `CI`.` Place it after X6 once Task 3 runs; in this task put it directly after X5.
flow-ci SKILL.md: at the end of step 1 (after "optional failures are reported, never block the loop)."), add a new indented paragraph under step 1 (3-space indent, same list item):
`   **CI-parity**: after classifying, run `/flow-audit` pass 8 (`{devflow_root}/skills/flow-audit/SKILL.md` → Passes → 8) against the PR head. Required checks otherwise green and it reports a `CI does not catch` line → `FLOW: GATE | CI does not catch: <X> | next: add the check to CI, or accept the gap`, and write the STATE `## Gate` block (`autonomy.md` → Gate record). Never edit a workflow, and never disable a check to get green.`
Also in Loop etiquette, the "human reviewer comments, an unfixable check, a secret-scan hit, or a decision needed" bullet → add ", a CI-parity gap" after "a secret-scan hit".
templates/architecture.md: in `## Smoke` only, add after the "Pass looks like" bullet one line:
`- **CI**: the same command runs in CI on every pull request (`/flow-audit` pass 8 checks this).`
  </action>
  <verify>rg -n "CI does not catch" plugins/devflow/skills/flow-audit/SKILL.md plugins/devflow/skills/flow-ci/SKILL.md && rg -n "runs in CI on every pull request" plugins/devflow/templates/architecture.md && bash scripts/budget-count.sh --check</verify>
  <done>Both skills carry the CI-parity text; architecture Smoke has the CI line; budget OK.</done>
</task>

<task type="auto">
  <name>Task 2: VERIFIED evidence records 1-3 key output lines</name>
  <files>plugins/devflow/templates/verification.md, plugins/devflow/references/verification.md, plugins/devflow/agents/flow-verifier.md</files>
  <action>
templates/verification.md: Truths table first row evidence cell `{`command` → result @ {short-sha}, or code trace}` →
`{`command` → "1–3 key output lines" → result @ {short-sha}, or code trace (no output)}`. Directly under the existing
`<!-- Evidence is frozen ... -->` comment add one comment line:
`<!-- A VERIFIED command proof quotes 1–3 key output lines (e.g. "Ran 412 tests … OK"). Keep them short: 2KB cap. Never paste a secret, token or connection string — file, line and pattern class only (conventions.md secret scan). -->`
Smoke section: `{result vs the declared pass condition}` → `{1–3 key output lines} → {result vs the declared pass condition}`.
references/verification.md: final paragraph "Evidence is **command + result + commit SHA**." →
"Evidence is **command + 1–3 key output lines + result + commit SHA** — the lines a reviewer who was not in the session needs to see what passed (a test count, the OK line, the status code). A code-trace proof has no output: keep the trace and say so. Keep excerpts short (the 2KB cap holds) and never paste a secret, token or connection-string value — file, line and pattern class only, as in the conventions.md secret scan."
Also in the Smoke gate "**Pass** → record the command and its result" → "record the command, 1–3 key output lines and its result".
flow-verifier.md: in the paragraph "For every truth: prove it ... Verdicts: VERIFIED (evidence recorded) ..." change "VERIFIED (evidence recorded)" → "VERIFIED (evidence recorded: the command, 1–3 key lines of its actual output, the result and the short SHA — never a secret value)". Do not rewrite anything else.
Leave templates/summary.md alone.
  </action>
  <verify>rg -n "1–3 key output lines|1–3 key lines" plugins/devflow/templates/verification.md plugins/devflow/references/verification.md plugins/devflow/agents/flow-verifier.md</verify>
  <done>All three files require the excerpt; redaction rule present.</done>
</task>

<task type="auto">
  <name>Task 3: X6 model-era instructions pass in --drift + description</name>
  <files>plugins/devflow/skills/flow-audit/SKILL.md</files>
  <action>
In `--drift`, directly after X5 (before the CI-parity line from Task 1), add:
`6. **X6 Model-era instructions** (report-only). Read `CLAUDE.md` and `AGENTS.md` (the project section and the DevFlow block) and, when this repo is the DevFlow plugin source, plugin skills and agent briefs only as needed to illustrate a finding. Flag text written for an older model: emphasis used as a steer (`IMPORTANT`, all-caps `NEVER`/`MUST`, `!`); reminders a current model can infer from the code (stack, layout, "where to look"); and two instruction files that contradict each other. A rule that is still a real project constraint is not a finding just because it says "never". Never recommend a `.env` or secret deny rule (S3 skips those too). Change no file in this run. Optional human follow-up: `/doctor prompt-audit` (Claude Code ≥ 2.1.283); when it is not available, say so and finish X6 by reading the files. X6 findings are MEDIUM or LOW and never raise a GATE on their own.`
Drift Severity sentence "Same report table as above with `pass` = `X1`–`X5`" → "`X1`–`X6` or `CI`". Drift intro "agent instructions say was built" leave as is.
Frontmatter description: "--drift (plan, STATE, decisions and CLAUDE.md vs code and git history)" → "--drift (plan, STATE, decisions and CLAUDE.md vs code and git history, plus CI-parity and a model-era instruction pass)"; and append ", CI-parity" after "principle conflicts" in the first sentence.
Then run `python3 site/build.py --check`; if it fails, run `python3 site/build.py` and include `site/public` in this commit.
  </action>
  <verify>rg -n "X6" plugins/devflow/skills/flow-audit/SKILL.md && head -4 plugins/devflow/skills/flow-audit/SKILL.md | rg "model-era" && python3 scripts/validate-plugin.py && python3 site/build.py --check</verify>
  <done>X6 present, description updated, site clean.</done>
</task>

<task type="auto">
  <name>Task 4: drop the do-not-open .env agent prose</name>
  <files>plugins/devflow/templates/agent-pointer.md, CLAUDE.md, AGENTS.md, plugins/devflow/agents/flow-executor.md, plugins/devflow/agents/flow-mapper.md, plugins/devflow/skills/flow-new/SKILL.md, plugins/devflow/skills/flow-harden/SKILL.md, plugins/devflow/skills/flow-workstream/SKILL.md, plugins/devflow/references/prod-readiness.md, plugins/devflow/references/conventions.md, plugins/devflow/templates/architecture.md, plugins/devflow/templates/audit-export.md, docs/execution-model.md</files>
  <action>
Rule: agents may read or edit local `.env*` and key files when the work needs them; never commit credential material, never echo a secret value in transcripts/docs/PR bodies, outgoing secret scan still runs; written-down references use env var names.
- agent-pointer.md, CLAUDE.md, AGENTS.md (identical edit in all three): "Never commit credential material — reference env vars by\nname and do not open `.env*` files." → "Never commit credential material or echo a secret value\n(transcripts, docs, PR bodies); refer to env vars by name. Reading or editing a local `.env*`\nfile when the work needs it is fine — the outgoing secret scan still runs." Keep line widths ~90 and the block under ~40 lines.
- flow-executor.md: final clause "Never open `.env*` or key files; reference env vars by NAME only." → "You may read or edit local `.env*` or key files when the task needs them; never commit or echo their values, and reference env vars by NAME in code comments, docs and commits." Touch nothing else (not the Test layer paragraph).
- flow-mapper.md: "**never open `.env`, `.env.local`, or other secret files; record NAMES only**" → "**you may open `.env*` files to collect names; record NAMES only, never values**".
- flow-new SKILL.md: "and `.env.example` (never open `.env` files)" → "and `.env.example` or local `.env*` files (names only, never values)".
- flow-harden SKILL.md Environment audit: "(accessor greps per the mapper's list; never open `.env*`)" → "(accessor greps per the mapper's list; `.env*` may be read for names, never values recorded)". Nothing else in the paragraph.
- flow-workstream SKILL.md step 4: "never read, print, or diff their contents" → "never print or diff their contents". (Extra file vs pack: same do-not-read prose, item 4.)
- prod-readiness.md item 3: "Never open `.env*`, user-secrets, or deployment-state files." → "`.env*`, user-secrets and deployment-state files may be read for names; never record or print a value from them." Keep the rest of item 3.
- conventions.md line ~84: "never open or echo their contents" → "never echo their contents". Do NOT touch the Secret scan section.
- templates/architecture.md Environment comment: "Discovery never opens .env* files: names come from code accessors and .env.example." → "Discovery records names only, never values: from code accessors, .env.example and local .env* files." (Extra: same rule, template.)
- templates/audit-export.md Controls: "`.env*` and key files are never opened; environment variables are referenced by name only." → "Secret values from `.env*` and key files are never committed or echoed; environment variables are referenced by name only." (Extra: the old control is no longer true.)
- docs/execution-model.md: "(env vars/parameters + provisioning source; `.env` files are never opened)" → "(env vars/parameters + provisioning source; names only, never values)". (Extra: doc states the old rule.)
  </action>
  <verify>! rg -n -i "(do not|never) open[^.]{0,30}\.env|\.env[^.]{0,20}never open" CLAUDE.md AGENTS.md plugins/devflow/templates/agent-pointer.md plugins/devflow/agents plugins/devflow/skills plugins/devflow/references | rg -v "flow-docs-audit|D5" && cmp CLAUDE.md AGENTS.md && python3 -m unittest tests.test_version_policy.PointerBlockTest tests.test_repo_docs.RootPointerFilesTest -v && git diff --quiet HEAD~0 -- plugins/devflow/templates/hooks/secret-scan-guard.py</verify>
  <done>No do-not-open .env agent prose remains outside scanners; pointer tests OK; scan guard unchanged.</done>
</task>

<task type="auto">
  <name>Task 5: release fragment + full checks</name>
  <files>changes/hallie-talk-followups.md</files>
  <action>
Create `changes/hallie-talk-followups.md`: line 1 `bump: minor`, line 2 one bullet paragraph:
"`/flow-audit` gains a CI-parity pass (default and `--drift`): `CI does not catch smoke: <command>` (HIGH) when no pull-request workflow runs the `## Smoke` command, and `CI does not catch: <proof>` for an executed plan's `<verify>` command CI never runs; `/flow-ci` raises the same gap as a GATE when checks are otherwise green, and never edits workflows. VERIFIED evidence now quotes 1–3 key output lines (never a secret value). `--drift` adds X6, a report-only model-era instruction pass (emphasis steers, code-inferable reminders, contradictions; optional `/doctor prompt-audit`). The DevFlow pointer block and agent briefs no longer tell agents not to open `.env*` files: reading them is fine, committing or echoing values is not, and the outgoing secret scan stays."
Then run the full checks: `python3 scripts/validate-plugin.py`, `python3 -m unittest discover -s tests -v`, `python3 scripts/check-links.py`, `python3 site/build.py --check`, `bash scripts/budget-count.sh --check`, `python3 scripts/check-change-fragment.py origin/main`, `python3 scripts/next-release.py`. Record exit codes and key lines in the SUMMARY.
  </action>
  <verify>python3 scripts/validate-plugin.py && python3 -m unittest discover -s tests && python3 scripts/check-links.py && python3 site/build.py --check && bash scripts/budget-count.sh --check && python3 scripts/check-change-fragment.py origin/main && python3 scripts/next-release.py</verify>
  <done>All checks exit 0; next-release previews a minor bump.</done>
</task>
</tasks>
