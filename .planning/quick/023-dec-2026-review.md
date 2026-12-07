<!-- .planning/quick/023-dec-2026-review.md -->
---
phase: quick-023
plan: 01
wave: 1
depends_on: []
files_modified:
  - scripts/validate-plugin.py
  - tests/test_validate_plugin.py
  - plugins/devflow/skills/flow-audit/SKILL.md
  - plugins/devflow/skills/flow-prod-readiness/SKILL.md
  - plugins/devflow/skills/flow-triage/SKILL.md
  - plugins/devflow/skills/telemetry-readiness/SKILL.md
  - plugins/devflow/skills/flow-hooks/SKILL.md
  - plugins/devflow/skills/flow-plan/SKILL.md
  - plugins/devflow/skills/flow-pr/SKILL.md
  - plugins/devflow/skills/flow-security-audit/SKILL.md
  - plugins/devflow/skills/flow-debug/SKILL.md
  - plugins/devflow/skills/flow-oracle/SKILL.md
  - plugins/devflow/skills/flow-design/SKILL.md
  - plugins/devflow/skills/flow-execute/SKILL.md
  - plugins/devflow/skills/flow-harden/SKILL.md
  - plugins/devflow/skills/flow-map/SKILL.md
  - plugins/devflow/skills/flow-migrate/SKILL.md
  - plugins/devflow/skills/flow-new/SKILL.md
  - plugins/devflow/skills/flow-quick/SKILL.md
  - plugins/devflow/skills/flow-verify/SKILL.md
  - plugins/devflow/references/hosts.md
  - plugins/devflow/agents/flow-executor.md
  - plugins/devflow/agents/flow-reviewer.md
  - plugins/devflow/templates/agent-pointer.md
  - CLAUDE.md
  - AGENTS.md
  - docs/providers.md
  - site/public/**
  - changes/dec-2026-review.md
files_new:
  - changes/dec-2026-review.md
autonomous: true
requirements: [DR-01 skill descriptions <=300 chars each and <=6000 total, enforced in CI, DR-02 code-over-stale-docs line in executor and agent pointer, DR-03 model tiers pinned by the validator instead of hosts.md prose, DR-04 net prompt_lines <= 0 vs base 3481, DR-05 minor change fragment]
must_haves:
  truths:
    - "python3 scripts/validate-plugin.py fails on a SKILL.md whose description is 301+ chars, and on a tree whose descriptions total 6001+ chars (tests in tests/test_validate_plugin.py)"
    - "python3 scripts/validate-plugin.py fails when flow-plan-checker.md says model: sonnet (tier pin test)"
    - "every DevFlow SKILL.md description is <= 300 chars and the 26 total <= 6000"
    - "bash scripts/budget-count.sh --check exits 0 with prompt_lines <= 3481"
    - "grep -n 'LITE_MAX_BYTES = 16384' plugins/devflow/scripts/flow-plan-lint.py hits; flow-plan-lint.py is not in the diff"
    - "python3 -m unittest discover -s tests -v OK; check-links.py, site/build.py --check exit 0; no existing test assertion removed or loosened"
  artifacts: [changes/dec-2026-review.md]
  key_links: ["validate-plugin.py -> DESC_MAX/DESC_TOTAL_MAX over skills", "validate-plugin.py -> MODEL_TIERS over agents"]
---

<!-- Prose for people follows the writing rule in references/conventions.md (about 80% of ASD-STE100). -->
<objective>
December review: keep DevFlow current and smaller. Trim skill descriptions to fit Claude Code's
skill-listing budget and enforce it in CI, add the code-over-stale-docs rule, and cut prose that
repeats agent frontmatter or the reviewer's prompt.
</objective>

<context>
.planning/STATE.md
scripts/validate-plugin.py
tests/test_validate_plugin.py
plugins/devflow/references/hosts.md (## Model tiers)
plugins/devflow/agents/flow-reviewer.md
plugins/devflow/agents/flow-executor.md
plugins/devflow/templates/agent-pointer.md
tests/test_version_policy.py (PointerBlockTest: root CLAUDE.md/AGENTS.md blocks must equal the template)
tests/test_review_lenses.py (flow-audit frontmatter must keep "--drift")
changes/README.md
the `## New descriptions` block at the end of this plan
</context>

<tasks>
<task type="auto">
  <name>Task 1: description budget check in validate-plugin.py, tests first</name>
  <files>tests/test_validate_plugin.py, scripts/validate-plugin.py</files>
  <action>
  First add to `ExplicitOnlySkillsTest` in tests/test_validate_plugin.py (same temp-copy pattern):
  - `test_over_length_description_fails`: replace flow-quick's `description:` value with `"x" * 301`; validator exit != 0 and stdout contains `flow-quick/SKILL.md: description is 301 chars, max 300`.
  - `test_description_total_over_budget_fails`: set every skill's description to `"x" * 240` (26 x 240 = 6240, each under 300); exit != 0 and stdout contains `skill descriptions total 6240 chars, max 6000`.
  Run them: both FAIL on the current validator (record that output).
  Then in scripts/validate-plugin.py, inside the existing `for path in skills:` loop, measure
  `len(description) + len(when_to_use)` (frontmatter values; when_to_use may be absent). Add above the loop:
  ```
  # Claude Code lists every skill's description (+ when_to_use) in one shared budget, 1% of the
  # context window by default, and drops the least-used descriptions when over it.
  DESC_MAX, DESC_TOTAL_MAX = 300, 6000
  ```
  Per-skill error: `f"{rel}: description is {n} chars, max {DESC_MAX} — lead with the use case, move flag detail into the body"`.
  After the loop, if the total is over: `f"skill descriptions total {total} chars, max {DESC_TOTAL_MAX}"`.
  Tier: small.
  </action>
  <verify>python3 -m unittest tests.test_validate_plugin.ExplicitOnlySkillsTest.test_over_length_description_fails tests.test_validate_plugin.ExplicitOnlySkillsTest.test_description_total_over_budget_fails -v passes; `python3 scripts/validate-plugin.py` now exits 1 naming the 9 over-length skills (expected until Task 2)</verify>
  <falsify>change `n > DESC_MAX` to `n > DESC_MAX + 1` → test_over_length_description_fails fails; revert</falsify>
  <done>Both new tests pass; the validator flags the real over-length descriptions.</done>
</task>

<task type="auto">
  <name>Task 2: trim the skill descriptions</name>
  <files>the 18 SKILL.md files listed in files_modified (flow-audit .. flow-verify)</files>
  <action>For each key in the `## New descriptions` JSON block at the end of this plan, replace that skill's single-line `description:` value with the JSON value exactly, except flow-audit: use "coverage" instead of "coverage both ways" (keeps it under 300). Change nothing else in those files (every dropped flag is already in the skill body; "Supports --provider ..." is already the body's **Agent provider** line). Then run `python3 site/build.py` to regenerate site/public (it renders descriptions) and stage site/public. Tier: small.</action>
  <verify>python3 scripts/validate-plugin.py exits 0; python3 -m unittest tests.test_validate_plugin tests.test_review_lenses tests.test_site tests.test_flow_copilot -v OK; python3 site/build.py --check exits 0</verify>
  <done>No description over 300; total <= 6000.</done>
</task>

<task type="auto">
  <name>Task 3: pin model tiers in the validator, cut the hosts.md role list</name>
  <files>tests/test_validate_plugin.py, scripts/validate-plugin.py, plugins/devflow/references/hosts.md, docs/providers.md</files>
  <action>
  Test first: `test_model_tier_change_fails` — set flow-plan-checker.md `model: opus` to `model: sonnet` in the temp copy; exit != 0, stdout contains `flow-plan-checker.md: model must be opus (MODEL_TIERS)`. Confirm it fails before the validator change.
  validate-plugin.py, next to `MODELS`:
  ```
  # Judgment roles run on the top tier, bounded roles a tier down (hosts.md → Model tiers).
  # Pinned here, not listed in prose, so a tier change is a reviewed diff to this table.
  MODEL_TIERS = {"opus": {"adjudicator", "consultant", "migrator", "plan-checker", "plan-reviewer",
                          "planner", "reviewer", "triager", "verifier"},
                 "sonnet": {"executor", "mapper", "prober", "researcher"}}
  ```
  In the agents loop, after the MODELS check: role = name minus the `flow-` prefix; expected tier = the key whose set holds the role; none → `err(f"{rel}: role not in MODEL_TIERS")`; mismatch → `err(f"{rel}: model must be {expected} (MODEL_TIERS)")`.
  hosts.md `## Model tiers`: replace the 6 lines from "Each `flow-*` agent declares its own `model:`. Judgment roles — planner," through "the highest-volume role, so it dominates cost." with exactly:
  ```
  Each `flow-*` agent's `model:` frontmatter is its tier: judgment roles on the top tier,
  bounded roles a tier down. The executor is deliberately in the cheap group: a plan is a
  complete, unambiguous executor prompt by design (`plan-format.md`), and it is the
  highest-volume role, so it dominates cost.
  ```
  docs/providers.md: "The per-role assignment is the reference's to state, not this page's." → "The per-role assignment is each agent file's `model:` line, pinned by `scripts/validate-plugin.py`." and "Provider dispatch mechanics, the full per-role model table, and cross-provider sandbox rules are specified in" → "Provider dispatch mechanics and cross-provider sandbox rules are specified in". Tier: small.
  </action>
  <verify>python3 -m unittest tests.test_validate_plugin tests.test_executor_model_lane -v OK; python3 scripts/validate-plugin.py exits 0; python3 scripts/check-links.py exits 0</verify>
  <falsify>remove "plan-checker" from the opus set → test_model_tier_change_fails fails (role not in MODEL_TIERS replaces the expected message); revert</falsify>
  <done>Tiers live in one checked table; hosts.md no longer lists roles (it omitted prober).</done>
</task>

<task type="auto">
  <name>Task 4: code-over-stale-docs line; cut the reviewer's duplicate Range section</name>
  <files>plugins/devflow/agents/flow-executor.md, plugins/devflow/templates/agent-pointer.md, CLAUDE.md, AGENTS.md, plugins/devflow/agents/flow-reviewer.md</files>
  <action>
  flow-executor.md: after the first body paragraph (ends "...where a token exists is a deviation."), insert one blank line and this one line:
  `Where a doc (README, MAP.md, CLAUDE.md, a plan's \`<context>\`) misdescribes the existing code, follow the code and list each mismatch in your return block.`
  agent-pointer.md: after the line "mistake gets a deterministic lint/check whose error explains the fix, not a prose rule." add the line
  `Where a doc misdescribes the code, follow the code; list each mismatch in your final reply.`
  Make the same one-line insertion inside the DEVFLOW block of root CLAUDE.md and AGENTS.md (PointerBlockTest requires byte equality).
  flow-reviewer.md: change line 8's "one **diff range** — stay in your lens;" to "one **diff range**, the whole of what you review — stay in your lens and range;" and delete the `## Range` section (its header, both paragraphs and the blank line after each) — line 8 and the Already-reported section already carry it, and the orchestrator computes ranges. Tier: small.
  </action>
  <verify>python3 -m unittest tests.test_version_policy tests.test_review_lenses tests.test_gsd_sync -v OK; grep -c "^## Range" plugins/devflow/agents/flow-reviewer.md prints 0</verify>
  <done>Rule present in both places; reviewer 5 lines shorter.</done>
</task>

<task type="auto">
  <name>Task 5: change fragment and full check</name>
  <files>changes/dec-2026-review.md</files>
  <action>Write changes/dec-2026-review.md:
  ```
  bump: minor
  December review: skill descriptions trimmed to fit Claude Code's skill-listing budget (1% of context by default) - each at most 300 chars, 6,000 total, enforced by `validate-plugin.py` in CI (flag detail stays in each skill body); executors and the CLAUDE.md/AGENTS.md pointer now follow the code where a doc misdescribes it and list each mismatch; agent model tiers are pinned by the validator instead of a hosts.md list (which had omitted `flow-prober`); the reviewer brief drops a Range section that repeated its prompt.
  ```
  Run the full CI set. Tier: behavior.</action>
  <verify>python3 scripts/validate-plugin.py && python3 -m unittest discover -s tests -v && python3 scripts/check-links.py && python3 site/build.py --check && bash scripts/budget-count.sh --check && python3 scripts/check-change-fragment.py origin/main && python3 scripts/next-release.py — all exit 0; budget prompt_lines <= 3481; grep -n LITE_MAX_BYTES plugins/devflow/scripts/flow-plan-lint.py shows 16384</verify>
  <done>Whole suite and budget green.</done>
</task>
</tasks>

## New descriptions

```json
{
"flow-audit": "Read-only consistency check of REQUIREMENTS, ROADMAP, plans, SUMMARYs, VERIFICATION and STATE: coverage both ways, drift, unmeasurable criteria, open clarifications. Use before executing a phase, before /flow-harden, or when planning docs feel out of sync. Modes - --docs, --drift, --safety, --export.",
"flow-prod-readiness": "Read-only production-readiness review of one deployed app's platform posture (edge, WAF, identity, private database, audit logging, restore, capacity, monitoring); each item pass, gap or unknown with an owner. Run per app before go-live, never per PR. Args - --app, --url, --env, --out.",
"flow-triage": "Pre-screen open, externally-authored pull requests against ARCHITECTURE.md, REQUIREMENTS.md and conventions.md and flag the promising ones for human review. Args - optional PR number(s), --all, --export. Drafts responses only; never posts, closes or merges.",
"telemetry-readiness": "Read-only check that every deployed service in an Aspire/ACA project sends traces, metrics and logs to a workspace-based Application Insights with the Azure sinks wired. Use at scaffold, when a service is added, before a PR, and around a deploy. Args - --scope, --env, --services.",
"flow-hooks": "Scaffold deterministic PreToolUse guard hooks (base-branch, protected-paths, secret-scan, dependency, destructive-git) into .claude/settings.json so DevFlow's hard rules hold even if an agent ignores them. Args - optional --only base,secret,paths,deps,destructive. No .planning/ required.",
"flow-plan": "Plan one roadmap phase - discuss decisions, optional research, write plans, check them. Args - phase number, plus optional --auto, --gaps, --research, --panel, --review. Use before executing a phase.",
"flow-pr": "Push the current feature branch to origin and open a pull request from verified work. Use when a phase or body of work is ready to integrate. Args - optional --adversarial (peer-provider review, adjudicated into a ledger).",
"flow-security-audit": "Optional pre-production security audit gate (Cloudflare harness patterns); opt-in only, never part of default /flow-* runs. Use when explicitly asked to security-audit, pen-test or run a full vulnerability review before UAT/prod. Modes: guidance (default) or full audit.",
"flow-debug": "Systematic debugging with persistent hypothesis state that survives sessions. Args - symptom description, --incident <alert, ServiceMonitor output or App Insights link>, or none to resume the newest open debug file. Use when the cause is unknown.",
"flow-oracle": "Ask an external frontier model for a second opinion via a curated context bundle. Args - question, plus optional --panel (multi-model cross-check), --followup NNN, or no args to resume the newest open consult. Use when stuck or before a high-stakes decision.",
"flow-design": "Write the app's design brief and tokens on top of the org brand base, or link and pull a Claude Design (claude.ai/design) design system; --refresh re-pulls. Required before UI builds; use up front on UI projects, or when the brand or design system changed.",
"flow-execute": "Execute all plans of a phase in dependency waves via parallel executor subagents, then verify. Args - phase number, optional --auto (skip confirmations). Use after /flow-plan.",
"flow-harden": "Production-hardening pass - audit the codebase against the Aspire production checklist, fix findings via a hardening plan. Use after all roadmap phases are verified, before /flow-uat.",
"flow-map": "Build or refresh codebase memory (MAP.md), distill docs (--docs path), or consolidate learnings (--refresh). Use on existing codebases before planning, or when the map is stale.",
"flow-migrate": "Convert a GSD (open-gsd/gsd-core) project's .planning/ to DevFlow format - history and context preserved, originals archived. Use once per GSD project, instead of /flow-new.",
"flow-new": "Initialize a Flow project (greenfield or existing repo) — creates .planning/ with requirements, roadmap, and state. Use when starting Flow work in a repo that has no .planning/ directory. Args - optional --tier full|lite.",
"flow-quick": "Do a small ad-hoc task with Flow guarantees (atomic commits, deviation rules, logged) without phase ceremony. Args - task description. Use for fixes and small features outside the roadmap.",
"flow-verify": "Re-verify an executed phase against its must_haves and walk the user through batched human checks. Args - phase number. Use standalone after changes, or when /flow-execute ended with human checks pending."
}
```
