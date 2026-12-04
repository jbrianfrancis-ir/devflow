---
phase: quick
plan: 019
wave: 1
depends_on: []
files_modified:
  - plugins/devflow/references/plan-format.md
  - plugins/devflow/references/test-policy.md
  - plugins/devflow/templates/plan.md
  - plugins/devflow/templates/architecture.md
  - plugins/devflow/agents/flow-planner.md
  - plugins/devflow/agents/flow-plan-checker.md
  - plugins/devflow/agents/flow-verifier.md
  - plugins/devflow/agents/flow-reviewer.md
  - plugins/devflow/agents/flow-triager.md
  - plugins/devflow/skills/flow-plan/SKILL.md
  - plugins/devflow/skills/flow-new/SKILL.md
  - plugins/devflow/skills/flow-verify/SKILL.md
  - plugins/devflow/skills/flow-pr/SKILL.md
  - plugins/devflow/skills/flow-ci/SKILL.md
  - plugins/devflow/skills/flow-debug/SKILL.md
  - plugins/devflow/skills/flow-security-audit/SKILL.md
  - plugins/devflow/skills/flow-harden/SKILL.md
  - plugins/devflow/scripts/flow-plan-lint.py
  - docs/execution-model.md
  - tests/test_one_off_routing.py
  - tests/test_flow_plan_lint.py
  - tests/test_test_policy_wiring.py
  - changes/tune-plans-and-tests.md
files_new:
  - tests/test_test_policy_wiring.py
  - changes/tune-plans-and-tests.md
autonomous: true
requirements: [QUICK-019]
must_haves:
  truths:
    - "plan-format.md has no 4KB soft target and no split signals; default is one plan per phase, split only for a real wave, a checkpoint/discovery boundary, or a plan too big for one executor session; size is never a revision issue"
    - "flow-plan-lint.py: LITE_MAX_BYTES = 16384, GUARD_MAX_PLANS = 20, GUARD_MAX_SMALL_PHASES = 4, guard line is informational; tests pass"
    - "test-policy.md opens with 'Default is no new test'; a new test needs a protects line in a protected category"
    - "<falsify> is required only where <verify> guards money/PII/security/external contract or a regression pin, in every tier"
    - "reviewer tests lens flags excess tests as well as missing ones"
    - "every spawn/fix site listed in the spec names test-policy.md, and tests/test_test_policy_wiring.py fails if one stops"
    - "scripts/budget-count.sh prompt_lines is below the 3455 baseline"
  artifacts:
    - tests/test_test_policy_wiring.py
    - changes/tune-plans-and-tests.md
  key_links:
    - "flow-plan step 3 planner prompt and step 4 checker prompt pass {devflow_root}/references/test-policy.md"
---

<objective>Tone DevFlow back on plan size/count and on test volume, per the spec. Prompt text plus
lint constants and their tests only — no new hook, skill, gate or Stop hook.</objective>

<context>
/tmp/devflow-tuning/SPEC.md (the full spec — read it first; it is the authority for wording intent)
/tmp/devflow-tuning/ROOT-CAUSES.md (file:line list, re-verified at 10207f2: all lines match)
docs/budget.md, scripts/budget-count.sh (prompt_lines baseline is 3455; it must go DOWN)
docs/releasing.md (change fragment format)
.github/workflows/lint.yml (the repo checks)
</context>

<tasks>
<task type="auto">
  <name>Task 1: Plan size/count prose — fewer, larger plans</name>
  <files>plugins/devflow/references/plan-format.md, plugins/devflow/templates/plan.md, plugins/devflow/agents/flow-planner.md, plugins/devflow/agents/flow-plan-checker.md, plugins/devflow/skills/flow-plan/SKILL.md, plugins/devflow/skills/flow-new/SKILL.md, docs/execution-model.md</files>
  <action>
- plan-format.md line 3: replace the whole size paragraph after the first two sentences ("A plan is an executor prompt... structure in `templates/plan.md`.") with: default is ONE plan per phase. Split only for (a) a real wave — independent work that can run in parallel with disjoint files, (b) a checkpoint or discovery boundary, or (c) a plan that cannot be executed in one executor session. Size is never a revision issue, never reported, never a reason to split; never trim prose to chase a size. Keep the lite tier sentence but with the new number: lite = one plan per phase and a hard cap of 16384 bytes (lint R8); if a lite plan will not fit, the work is not lite-sized — set `tier` to `full`. Keep `flow-split-plan.py` mentioned once as the mechanical tool when a split is warranted.
- plan-format.md line 8 (Plan lint): "exceeds 4096 bytes (R8)" -> "exceeds 16384 bytes (R8)".
- plan-format.md line 13: "Phase wall-clock is the sum of its waves, so build the widest graph the real edges allow." -> keep the wall-clock fact but say parallelism is a reason to split only when the work is really independent; do not split to manufacture width.
- plan-format.md line 22: delete the whole "Split signals" paragraph (its useful content moves to line 3).
- templates/plan.md line 1 comment: drop "4KB soft target, not a gate." (keep the rest).
- flow-planner.md:17: replace with: prefer fewer, larger plans — one plan per phase by default; split only on plan-format.md's three reasons; never split to chase size; lite tier: one plan, 16KB hard cap. Never shrink scope to fit a plan. :19: replace "Build the widest graph the real edges allow." with "Do not split work only to widen the graph."
- flow-plan-checker.md:20 "Missed width": replace with **Over-split**: plans in the same subsystem that could be one plan (no real wave, checkpoint or discovery boundary between them, and together executable in one session) are an issue — correct is one merged plan. Keep the fake-edges sentence. :21 check 5: delete the sentence "Full tier: plan-format.md's split signals are issues too (the plan must split); the lite tier writes one plan per phase and skips them." and add "Plan size is never an issue."
- flow-plan SKILL step 3 (line 20): the guard sentence becomes: "An `INFO plan-count` line is information only: it never blocks and never asks the user anything — print it, log it to JOURNAL.md, and continue." Delete "show it to the user and offer to collapse ... real decisions." and the separate "Under `--auto`, print it, log it to JOURNAL.md, and continue." sentence. Keep "(thresholds live only in that script)" and "The step 4 lint prints the same line once the plans exist."
- flow-plan SKILL step 4 (line 22): delete the size-check block from "first run the size check yourself" through "so the number stays honest." Replace with one clause: lite tier only, `wc -c` is not needed because lint R8 enforces the hard cap. Also remove "(size never blocks outside lite)", "— size is not among them", "same spirit as the size check (...quote...)", and "re-measure size for the record only". Keep every other step-4 rule (deletion diff, checker, lint, iteration caps, escalation) exactly.
- flow-new SKILL line 24: "a hard 4KB plan cap" -> "a hard 16KB plan cap".
- docs/execution-model.md line 7: "and the split signals that force a plan apart" -> "and when a phase splits into more than one plan".
Net prompt lines must not grow: prefer editing lines in place to adding lines. Tier: small.
  </action>
  <verify>! grep -rnE "4KB|4096|[Ss]plit signals|must split|Missed width|widest graph|offer to collapse" plugins/devflow/references/plan-format.md plugins/devflow/templates/plan.md plugins/devflow/agents/flow-planner.md plugins/devflow/agents/flow-plan-checker.md plugins/devflow/skills/flow-plan/SKILL.md plugins/devflow/skills/flow-new/SKILL.md docs/execution-model.md && grep -c "16384" plugins/devflow/references/plan-format.md</verify>
  <falsify>Re-insert "**Split signals** —" at the start of a new line in plan-format.md: the negated grep matches and the verify fails.</falsify>
  <done>No size target or split signal remains in prompt text; one-plan-per-phase default stated; checker flags over-split.</done>
</task>

<task type="auto">
  <name>Task 2: Lint constants and their tests</name>
  <files>plugins/devflow/scripts/flow-plan-lint.py, tests/test_one_off_routing.py, tests/test_flow_plan_lint.py</files>
  <action>
- flow-plan-lint.py: `LITE_MAX_BYTES = 16384`; docstring line 20 "over 4096 bytes" -> "over 16384 bytes"; R8 comment at ~430 "makes 4KB a hard cap" -> "makes 16KB a hard cap". `GUARD_MAX_PLANS = 20`, `GUARD_MAX_SMALL_PHASES = 4` (keep the two lines adjacent, exactly `GUARD_MAX_PLANS = 20\nGUARD_MAX_SMALL_PHASES = 4\n`).
- plan_count() over-guard message becomes exactly:
  f"INFO plan-count: {plans} plans across {phases} phases (guard: >{GUARD_MAX_PLANS} plans, or >{GUARD_MAX_SMALL_PHASES} phases on a lite/one-off job). Information only - planning continues; nothing to stop or collapse."
  Keep the config-read-error line as `WARN plan-count: could not read ...` (a real read failure). Update the docstring ("`INFO plan-count:` line when over"). In main(), print `result["plan_count"]` when it starts with "INFO" or "WARN" (was only "WARN").
- tests/test_one_off_routing.py: module docstring numbers 8/2 -> 20/4; WARN constant -> INFO with the exact new text (rename the constant to INFO, and assert_warns -> assert_informs); `test_flow_plan_runs_the_guard_before_planning`: assert "--plan-count --adding", "never blocks", "never asks", "log it to JOURNAL.md, and continue" in step3 and assertNotIn "offer to collapse"; `test_thresholds_live_only_in_the_script`: "GUARD_MAX_PLANS = 20\nGUARD_MAX_SMALL_PHASES = 4\n", and assertNotIn ">20" / "20 plans" in the three docs. Re-size fixtures: 21 plans informs ([11, 10]), 20 plans quiet ([10, 10], "plan-count: 20 plans across 2 phases (under the guard)"), adding: tree([10, 10]) then 03-p3 --adding 1 -> 21 plans, 3 phases; lite five phases inform ([1]*5 -> 5, 5), lite four quiet ([1]*4); one_off full five phases inform; full five quiet; regular-lint case [1, 10, 10] -> 21, 3. assert_quiet keeps assertNotIn("WARN") and adds assertNotIn("INFO").
- tests/test_flow_plan_lint.py LiteTier: docstring "4KB" -> "16KB"; big_plan pads 16500 "x" chars; expected message "16384-byte hard cap".
Tier: small (targeted tests only).
  </action>
  <verify>python3 -m unittest tests.test_one_off_routing tests.test_flow_plan_lint -v 2>&1 | tail -5  — expect "OK" and test names test_lite_plan_over_cap_is_r8 ... ok in the output</verify>
  <falsify>Set GUARD_MAX_PLANS = 8 in flow-plan-lint.py: test_thresholds_live_only_in_the_script and test_eight... (now twenty) quiet test fail.</falsify>
  <done>Constants loosened, guard informational, both test modules green.</done>
</task>

<task type="auto">
  <name>Task 3: Test policy — default is no new test</name>
  <files>plugins/devflow/references/test-policy.md, plugins/devflow/references/plan-format.md, plugins/devflow/templates/plan.md, plugins/devflow/agents/flow-plan-checker.md, plugins/devflow/agents/flow-reviewer.md, plugins/devflow/agents/flow-triager.md, plugins/devflow/skills/flow-pr/SKILL.md, plugins/devflow/skills/flow-ci/SKILL.md, plugins/devflow/skills/flow-debug/SKILL.md, plugins/devflow/skills/flow-security-audit/SKILL.md, plugins/devflow/templates/architecture.md</files>
  <action>
- test-policy.md: insert at the top of `## Defaults` (as Default 0, before item 1) one bullet: **Default is no new test.** A new test needs a one-line `protects: …` naming one category from `## What every test must protect` (money/fee, PII/security, external contract, a real past defect, dense pure logic, user-visible behaviour through a real entry point). Extend an existing test before adding a file. No test per task, per truth or per requirement; a truth proven by a command, `## Smoke` or a code trace needs no new test. Cover code as implemented now; no mock-everything or implementation-copying tests.
  Default 3 regression pins bullet -> "one behavior-level test through a real entry point per real defect, naming the defect; none for typos, copy, config, lint, CI or review nits".
  Default 5 -> scope it: failing-first behavior test only for money/PII/security, external-contract or regression-pin work; elsewhere not required.
  Line 24 "Unsure → **Behavior**." -> "Unsure → **Small**, unless the change touches money/PII/security, an external contract, or fixes a real defect (then **Behavior**)."
  Behavior tier bullet (line 23): "Prove it at the behavior level" — keep, but make clear proof may reuse existing tests/Smoke; a new test only under Default 0.
  Keep the file's net line count at or below its current 76 lines (edit in place).
- plan-format.md Negative control (line 18): `<falsify>` is required ONLY on a task whose `<verify>` guards money/PII/security, an external contract, or a regression pin — in every tier; other tasks omit it without comment. Fold the existing lite-tier sentence into this rule (delete it as a separate carve-out). Line 16: "plus `<falsify>` alongside `<verify>` whenever `<verify>` is a command" -> "plus `<falsify>` where Negative control below requires it". Line 31: add "Default is no new test (test-policy.md)".
- templates/plan.md falsify comment: "{concrete mutation ... Omit only when verify is a human-check.}" -> "{only when verify guards money/PII/security, an external contract or a regression pin: one concrete mutation that makes it fail — executor applies, confirms failure, reverts}".
- flow-plan-checker.md 5b: the opening becomes "a command `<verify>` that guards money/PII/security, an external contract or a regression pin with no `<falsify>` ... is an issue; a missing `<falsify>` elsewhere is not an issue." Drop the trailing "Lite tier: only a verify guarding ..." sentence (now the general rule). 5c: add "a task that adds a test file with no `protects:` line in a test-policy.md category, or a test per task/truth/requirement, is an issue; `Tier: behavior` on a change outside money/PII/security/contract/real-defect is an issue".
- flow-reviewer.md:35 tests lens: replace "a bug fixed with no regression test, a `must_haves.truths` entry with nothing exercising it," with "a real defect in a protected category (money, PII/security, external contract) or a user-visible one fixed with no behavior-level test; a protected-category truth with nothing exercising it (a truth proven by command, Smoke or code trace is fine);" and add EXCESS: "too many tests — a new test with no `protects:` line, mirror/mock-everything tests, per-phase test folders, more tests than the change warrants". :42 should-fix "a missing regression test" -> "a missing regression test for a protected-category or user-visible defect, or excess tests".
- flow-triager.md:62 "a bug fix with no regression test" -> "a fix of a real protected-category or user-visible defect with no behavior-level regression test".
- flow-pr SKILL :32 "a fixed bug gets a regression test in the same commit (conventions.md)" -> "read `{devflow_root}/references/test-policy.md` before adding any test: a fixed bug gets one behavior-level regression test in the same commit only when it is a real past defect in a protected category or user-visible; none otherwise". :42 "fix, regression-test, commit" -> "fix, test only per test-policy.md, commit".
- flow-ci SKILL :21 "A logic bug fixed here gets a regression test in the same commit" -> "Read `{devflow_root}/references/test-policy.md` before adding any test: a real defect in a protected category or a user-visible one gets one behavior-level regression test in the same commit; none otherwise".
- flow-debug SKILL :22 "convert the repro into a regression test under `tests/` ..." -> only when the defect is a real past bug in a protected category (money, PII/security, external contract) or user-visible: one behavior-level regression test (fails before, passes after) per `{devflow_root}/references/test-policy.md`; otherwise none, say why in Resolution. Keep the rest of the line.
- flow-security-audit SKILL :30 "plus a regression test" -> "plus one behavior-level regression test when the finding is a real defect (test-policy.md)".
- templates/architecture.md :30 "regression test per bug fix" -> "one behavior-level regression test per real protected-category or user-visible bug fix".
Tier: small.
  </action>
  <verify>grep -n "Default is no new test" plugins/devflow/references/test-policy.md && grep -c "too many tests" plugins/devflow/agents/flow-reviewer.md && ! grep -n "Unsure → \*\*Behavior\*\*" plugins/devflow/references/test-policy.md && ! grep -n "regression test per bug fix" plugins/devflow/templates/architecture.md</verify>
  <falsify>Delete the "Default is no new test" bullet from test-policy.md: the first grep exits 1.</falsify>
  <done>Policy says default no new test; falsify narrowed in all tiers; reviewer flags excess; fixers add tests only for protected/real defects.</done>
</task>

<task type="auto">
  <name>Task 4: Wire test-policy.md into every spawn/fix site, plus a guard test</name>
  <files>plugins/devflow/skills/flow-plan/SKILL.md, plugins/devflow/skills/flow-verify/SKILL.md, plugins/devflow/skills/flow-harden/SKILL.md, plugins/devflow/agents/flow-planner.md, plugins/devflow/agents/flow-plan-checker.md, plugins/devflow/agents/flow-verifier.md, tests/test_test_policy_wiring.py</files>
  <action>
- flow-plan SKILL step 3 planner path list: add `{devflow_root}/references/test-policy.md` right after `{devflow_root}/references/plan-format.md`. Step 4 checker spawn: "with the plan-format reference path" -> "with the plan-format and `{devflow_root}/references/test-policy.md` paths".
- flow-verify SKILL step 1: add `{devflow_root}/references/test-policy.md` after `{devflow_root}/references/verification.md` in the spawn list.
- flow-harden SKILL step 3 Audit: append one sentence: "**Tests**: walk `{devflow_root}/references/test-policy.md` → Pruning checklist; excess tests are findings like missing ones."
- flow-planner.md line 10: "First read the plan-format reference" -> "First read the plan-format and test-policy references at the paths given in your prompt". flow-plan-checker.md line 10: "Read the plan-format reference" -> "Read the plan-format and test-policy references". flow-verifier.md: in its opening rules (near line 8-15) add one clause in an existing line: tests follow `test-policy.md` (path in your prompt) — a truth proven by a command, Smoke or code trace needs no new test.
- flow-pr / flow-ci fix steps already name test-policy.md after Task 3; flow-execute:14/24 and flow-quick:15-16 already pass it — do not touch them.
- New tests/test_test_policy_wiring.py (unittest, stdlib only, ~30 lines; module docstring line: "protects: the spawn/fix prompts that carry test-policy.md (a dropped path silently restores test bloat)"). One table of (relative path under plugins/devflow, start marker, end marker) slices and one test that asserts "test-policy.md" appears in each slice: flow-plan SKILL "3. **Plan**".."4. **Check**" (planner prompt), "4. **Check**".."4b." (checker prompt); flow-verify SKILL step "1. Spawn `flow-verifier`" to the next newline; flow-pr SKILL the fix paragraph containing "Fixes commit as" (slice from "Fixes commit as" 600 chars or to next "\n\n"); flow-ci SKILL from "**Caused by this branch**" to next newline; flow-harden SKILL from "3. **Audit**" to next "\n\n"; flow-execute SKILL whole file; flow-quick SKILL whole file; agents flow-planner.md, flow-plan-checker.md, flow-verifier.md whole files. Use subTest per row; failure message names the file and says "lost its test-policy.md reference — add the path back to the prompt".
Tier: small.
  </action>
  <verify>python3 -m unittest tests.test_test_policy_wiring -v 2>&1 | tail -4 — expect "OK" and "test_" name with "... ok"</verify>
  <falsify>Remove `{devflow_root}/references/test-policy.md` from flow-verify SKILL step 1: the wiring test fails naming skills/flow-verify/SKILL.md.</falsify>
  <done>Every listed site names test-policy.md and the guard test proves it.</done>
</task>

<task type="auto">
  <name>Task 5: Release fragment and full repo checks</name>
  <files>changes/tune-plans-and-tests.md</files>
  <action>
Create changes/tune-plans-and-tests.md: line 1 `bump: minor`, line 2 one release-note bullet in the style of the other fragments: fewer, larger plans (one plan per phase by default; 4KB soft target and split signals removed; checker flags over-split; lite cap 4096 -> 16384 bytes; plan-count guard 20 plans / 4 phases and informational only) and fewer tests (test-policy "default is no new test" with a protects line; `<falsify>` only on money/PII/security/contract/regression-pin verifies; reviewer tests lens flags excess; fixers add one behavior-level regression test only for real protected-category or user-visible defects; test-policy.md now passed to planner, plan-checker and verifier, guarded by tests/test_test_policy_wiring.py). Do NOT edit CHANGELOG.md or any manifest.
Then run every lint.yml step from the repo root and fix anything this change broke (never weaken an unrelated test):
python3 scripts/validate-plugin.py; python3 -m unittest discover -s tests; python3 scripts/check-links.py; python3 site/build.py --check (if it fails because generated site content is stale from this change, run `python3 site/build.py` and commit the regenerated files); bash scripts/budget-count.sh --check; python3 scripts/check-change-fragment.py origin/main; python3 scripts/next-release.py.
prompt_lines from `bash scripts/budget-count.sh` must be < 3455 (baseline at 10207f2). If not, tighten text you added in Tasks 1-4 (never cut unrelated content).
Record each command and its key output line in the SUMMARY. Tier: behavior (full suite).
  </action>
  <verify>python3 -m unittest discover -s tests 2>&1 | tail -3 shows "OK"; bash scripts/budget-count.sh --check exits 0 and prints prompt_lines below 3455; python3 scripts/check-change-fragment.py origin/main exits 0</verify>
  <done>All lint.yml checks pass; fragment present; prompt_lines lower than baseline.</done>
</task>
</tasks>
