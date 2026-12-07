<!-- .planning/quick/024-overplanning-cuts.md -->
---
phase: quick-024
plan: 01
wave: 1
depends_on: []
files_modified: [plugins/devflow/skills/flow-plan/SKILL.md, plugins/devflow/agents/flow-plan-checker.md, plugins/devflow/agents/flow-verifier.md, plugins/devflow/references/verification.md, plugins/devflow/references/plan-format.md, plugins/devflow/skills/flow-execute/SKILL.md, plugins/devflow/agents/flow-planner.md, plugins/devflow/skills/flow-next/SKILL.md, tests/test_overplanning_cuts.py, tests/test_gsd_sync.py, changes/overplanning-cuts.md]
files_new: [tests/test_overplanning_cuts.py, changes/overplanning-cuts.md]
autonomous: true
requirements: [OC-1 small/doc-only/gap work skips planner+checker, OC-2 executed plans frozen, OC-3 checker blocking/security only + max 2 spawns, OC-4 one gap wave + rare-case cutoff, OC-5 planner 12 KB advisory target, OC-6 auto tier for existing projects]
must_haves:
  truths:
    - "python3 -m unittest tests.test_overplanning_cuts tests.test_gsd_sync -> OK (both failed on base 4efcd16: 26 + 1 failures)"
    - "bash scripts/budget-count.sh prints prompt_lines < 3478; grep -n 'LITE_MAX_BYTES = 16384' plugins/devflow/scripts/flow-plan-lint.py hits; flow-plan-lint.py has no diff"
    - "python3 -m unittest discover -s tests OK; validate-plugin.py, check-links.py, site/build.py --check, budget-count.sh --check, check-change-fragment.py origin/main exit 0; next-release.py previews a minor bump"
  artifacts: [changes/overplanning-cuts.md]
  key_links: ["flow-execute step 4 gaps -> /flow-plan --gaps -> step 1 quick route", "flow-plan step 6 gaps commit -> flow-execute one-wave count"]
---

<objective>Six over-planning cuts in prompt text, per ~/dev/_wt/devflow-overplan.SPEC.md section 7 and ~/dev/_wt/devflow-overplan.prompt.md. Tests are already written (failing on base); make them pass.</objective>

<context>Spec + pack above (wording source). tests/test_overplanning_cuts.py pins the exact phrases below. Edit inside existing lines only: add no line to any plugins/devflow file (prompt_lines must drop). Never touch flow-plan-lint.py, skill/agent descriptions, or a cap in docs/budget.md.</context>

<tasks>
<task type="auto">
  <name>Task 1: flow-plan SKILL.md (cuts 1, 2, 3, 4, 6)</name>
  <files>plugins/devflow/skills/flow-plan/SKILL.md</files>
  <action>(a) Pre-flight: append ` **Tier**: \`config.json\` has no \`tier\` → choose it once by \`/flow-new\` step 2a's Tier rule (\`{devflow_root}/skills/flow-new/SKILL.md\`; for an existing tree, count its source lines), write it to \`config.json\`, and tell the human in one line: \`tier: <lite|full> — <reason> (edit config.json "tier" to switch)\`.` (b) Step 1: replace from `1. **Discuss**` through `drop it if the user wants the phase planned.` with: `1. **Small work skips planner and checker** (every mode, \`--gaps\` included): read the phase's ROADMAP row + its REQ lines (\`--gaps\`: VERIFICATION.md's gaps). When the work — the phase, or every gap — is doc-only (paths under \`.planning/**\`) or touches ≤2 source files, and needs no new decision, spawn neither planner nor checker: say so in one line and run the \`/flow-quick\` path (one executor, atomic commits) with the phase goal or gap list as its task; then, for gaps, run the \`/flow-verify N\` flow so VERIFICATION.md is current, or for a phase mark its ROADMAP row done. The human overrides by asking for the plan. **Discuss** (skip in \`--gaps\`, and in \`--auto\` outside the lite tier):` then keep `Identify genuinely open decisions …`. (c) Step 1: `every plan in the phase is re-scanned` → `every plan in the phase with no SUMMARY.md is re-scanned`, and after `now contradicts` add ` (a plan with a SUMMARY is frozen history: DECISIONS.md and STATE.md Decisions win over its prose, and it gets no marker or edit)`. (d) Step 4: replace the two sentences `A return that says \`PASS\` … never the sentinel. Otherwise, before respawning the planner,` with `Fix a mechanical issue (a rename, a count, a path) inline yourself and re-run the lint instead of respawning the planner. A second round runs only for a \`[blocking]\` or \`[security]\` issue you could not fix inline, or a lint finding that survives — the tags decide, never the \`PASS\` line; anything else continues. For that round, before respawning the planner,` and replace `Max 3 iterations (lite tier: one — … and the phase proceeds);` with `Max 2 checker spawns in every tier;`. (e) Step 4b: `max 3 rounds total` → `max 2 rounds total`. (f) Step 6: after `` `chore(flow): plan phase NN` `` add ` (\`--gaps\`: \`chore(flow): plan phase NN gaps\`, which \`/flow-execute\` step 4 counts)`.</action>
  <verify>python3 -m unittest tests.test_overplanning_cuts tests.test_gsd_sync tests.test_lite_tier tests.test_test_policy_wiring (flow-plan subtests pass)</verify>
  <done>No `Max 3`, `max 3 rounds`, `[nit]` or `offer \`/flow-quick\` instead` left in the file; line count unchanged.</done>
</task>
<task type="auto">
  <name>Task 2: checker, verifier, verification.md, plan-format.md (cuts 2, 3)</name>
  <files>plugins/devflow/agents/flow-plan-checker.md, plugins/devflow/agents/flow-verifier.md, plugins/devflow/references/verification.md, plugins/devflow/references/plan-format.md</files>
  <action>Checker 1b: `and no plan in the phase states something that resolution contradicts.` → `and no plan in the phase without a SUMMARY states something that resolution contradicts — plans with a SUMMARY are frozen history (DECISIONS.md / STATE.md Decisions win; never ask to mark or edit them).` Checker: replace the five lines from `Return exactly one of:` through `Nothing else.` with ONE line: `Return exactly \`PASS\`, or numbered issues one per line, \`N. [blocking|security] [plan-id/task] problem — what correct looks like\` (one tag each, in every tier, the lite tier included): \`[blocking]\` = would fail to execute, misses a REQ-ID, breaks a locked D-NN, or has a \`<verify>\` that cannot fail; \`[security]\` = auth, secrets, money, PII. A checklist finding that fits neither tag is not reported: return no nits, and do not report what a compiler, the plan lint or the executor will catch (identifier collisions, counts in a falsify). Nothing else.` Verifier line 8: after `(commands run, tests executed, code traced).` insert ` Plans with a SUMMARY are frozen history: prose in an executed plan that predates a later decision is not a GAP (the decision lives in DECISIONS.md, STATE.md Decisions or CONTEXT.md) — verify the current behavior against the latest decision, and never ask to mark or edit the old plan.` verification.md line 12: append ` Plans with a SUMMARY are frozen history: prose in an executed plan that predates a later decision is not a GAP — verify the current behavior against the latest decision (DECISIONS.md, STATE.md Decisions, CONTEXT.md).` plan-format.md Gates: `max 3 iterations (lite tier: one, per \`/flow-plan\` step 4)` → `max 2 checker spawns in every tier, the second only for a \`[blocking]\`/\`[security]\` issue or a lint finding (\`/flow-plan\` step 4)`.</action>
  <verify>python3 -m unittest tests.test_overplanning_cuts tests.test_lite_tier</verify>
  <done>Checker file is 4 lines shorter; the other three keep their line counts.</done>
</task>
<task type="auto">
  <name>Task 3: flow-execute, flow-planner, flow-next (cuts 1, 4, 5, 6)</name>
  <files>plugins/devflow/skills/flow-execute/SKILL.md, plugins/devflow/agents/flow-planner.md, plugins/devflow/skills/flow-next/SKILL.md</files>
  <action>flow-execute step 4: replace `` - `gaps` → print them; update STATE `` with `` - `gaps` → first apply `/flow-pr`'s rare-case cutoff to each gap: likelihood × severity < 5 → a `TODOS.md` line and no plan (never for a Smoke failure or a gap touching security, auth, secrets, money or PII); no gap left → continue as `pass`, naming the TODOS lines in VERIFICATION.md. Print the rest, with `doc-only gap → /flow-quick` beside each gap whose paths all sit under `.planning/**` (`/flow-plan N --gaps` routes it there). A phase gets one `--gaps` plan wave: when git log already has `chore(flow): plan phase NN gaps`, stop with the `[REPEAT]` GATE below instead of routing. Otherwise update STATE ``. flow-planner line 17: replace the whole bullet with `- One plan per phase by default; split only on plan-format.md's three reasons, never to chase size. Write to a target ≤12 KB per plan — advisory, never a gate: meet it by writing less, never by splitting or cutting scope. Lite tier (your prompt names it): one plan, 16KB hard cap. Spend effort on the plan, not on rehearsal: read source by targeted grep, not whole files; do not dry-run verifies or falsifies on a scratch copy; do not run the test suite to time it.` flow-next line 10: append ` No \`tier\` in \`.planning/config.json\` → set it first by \`/flow-plan\`'s pre-flight Tier rule (once; it tells the human).`</action>
  <verify>python3 -m unittest tests.test_overplanning_cuts tests.test_flow_execute_skill</verify>
  <done>Each file keeps its line count.</done>
</task>
<task type="auto">
  <name>Task 4: fragment + full gate</name>
  <files>changes/overplanning-cuts.md</files>
  <action>Write two lines: `bump: minor` then `Less over-planning: small, doc-only and \`--gaps\` work (≤2 source files, no new decision) runs the \`/flow-quick\` path with no planner or checker; plans with a SUMMARY are frozen history for \`/flow-plan\`, the checker and the verifier; the plan checker reports only \`[blocking]\`/\`[security]\` issues (no nits, nothing a compiler or the lint catches), with max 2 spawns in every tier and mechanical fixes made inline; \`/flow-execute\` sends rare-case gaps (likelihood × severity < 5) to TODOS.md and allows one \`--gaps\` plan wave per phase; the planner gets an advisory 12 KB target and effort rules; a project with no \`tier\` gets one from \`/flow-new\`'s rule on its next \`/flow-plan\` or \`/flow-next\`.` Then run every lint.yml step. Tier: behavior (prompt contract change).</action>
  <verify>python3 scripts/validate-plugin.py && python3 -m unittest discover -s tests && python3 scripts/check-links.py && python3 site/build.py --check && bash scripts/budget-count.sh --check && python3 scripts/check-change-fragment.py origin/main && python3 scripts/next-release.py</verify>
  <done>All exit 0; prompt_lines and its before/after recorded in the SUMMARY.</done>
</task>
</tasks>
