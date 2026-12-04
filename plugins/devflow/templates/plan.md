<!-- .planning/phases/NN-slug/NN-MM-PLAN.md — a plan is an executor prompt: complete, unambiguous. -->
---
phase: NN-slug
plan: MM
wave: 1
depends_on: []           # plan ids whose OUTPUT this plan consumes — real edges only, e.g. [01-01]
files_modified: []       # same-wave plans must not overlap
files_new: []            # files this plan creates (each also in files_modified) — plan lint R6
autonomous: true         # false if any checkpoint task
requirements: [REQ-01]   # never empty
must_haves:
  truths: []             # observable behaviors that prove the goal
  backstop_truths: []    # truths the requirements don't settle — verifier abstains without a real test
  artifacts: []          # files that must exist
  key_links: []          # critical connections ("X calls Y")
---

<!-- Prose for people follows the writing rule in references/conventions.md (about 80% of ASD-STE100). -->
<objective>{What this plan accomplishes and why — 2 lines.}</objective>

<context>
{Paths only, no contents: .planning/PROJECT.md, .planning/codebase/MAP.md, relevant source files.
Reference a prior plan's SUMMARY only if this plan genuinely uses its outputs.}
</context>

<tasks>
<task type="auto">
  <name>Task 1: {action-oriented name}</name>
  <files>{paths}</files>
  <action>{specific implementation — what to build and how; a task that runs or adds tests ends with Tier: small|behavior (plan-format.md)}</action>
  <verify>{command or observable check; human verification goes in <human-check> for end-of-phase batching}</verify>
  <falsify>{only when verify guards money/PII/security, an external contract, a regression pin or an earlier phase's truth: one concrete mutation that makes it fail — executor applies, confirms failure, reverts}</falsify>
  <done>{acceptance criteria}</done>
</task>
<!-- type="checkpoint:decision" or "checkpoint:human-action" for human gates -->
</tasks>

<!-- Production deploy/redeploy goes here, never in <tasks>. /flow-execute does not run this block. After the PR merges: /flow-uat then /flow-release, or the commands below. Omit the block when the plan has no production deploy. -->
<post-merge>
</post-merge>
