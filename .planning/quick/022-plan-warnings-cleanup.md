<!-- .planning/quick/022-plan-warnings-cleanup.md -->
---
phase: quick-022
plan: 01
wave: 1
depends_on: []
files_modified:
  - plugins/devflow/scripts/flow-plan-lint.py
  - plugins/devflow/skills/flow-plan/SKILL.md
  - plugins/devflow/references/plan-format.md
  - tests/test_one_off_routing.py
  - .planning/TODOS.md
  - changes/plan-warnings-cleanup.md
files_new:
  - changes/plan-warnings-cleanup.md
autonomous: true
requirements: [PW-01 remove plan-count guard and every caller, PW-02 delete Split signals / soft-target language, PW-03 R8 lite 16384-byte cap unchanged, PW-04 minor-bump fragment]
must_haves:
  truths:
    - "`git grep -n -i -E 'plan-count|plan_count|GUARD_MAX|soft target|split signals|>4 tasks|>5 files|--adding' -- . ':!CHANGELOG.md' ':!.planning' ':!changes/tune-plans-and-tests.md'` prints nothing (exit 1)"
    - "`grep -n 'LITE_MAX_BYTES = 16384' plugins/devflow/scripts/flow-plan-lint.py` hits, and the R8 block (read_config + `size > LITE_MAX_BYTES`) and plan-format.md line 3's lite hard-cap sentence are byte-unchanged"
    - "flow-plan-lint.py on a phase tree with 21 plans across 2 phases prints no plan-count line; exit code 0 with 0 findings (same as before the guard was removed); `--plan-count` is now an argparse error (exit 2)"
    - "plan-format.md keeps line 3's three split reasons (real wave, checkpoint/discovery boundary, one executor session) and has no Split signals paragraph"
    - "python3 -m unittest discover -s tests -v OK; validate-plugin.py, check-links.py, budget-count.sh --check, site/build.py --check exit 0; next-release.py previews 0.67.0 (minor)"
  artifacts: [changes/plan-warnings-cleanup.md]
  key_links: ["flow-plan step 3 -> spawn flow-planner directly (no guard run)", "lint R8 -> read_config (kept)"]
---

<objective>
Drop the project-wide plan-count guard (noise on every medium project) and the self-contradicting
"Split signals" paragraph. Pack: /tmp/grokbot/planwarn/pack.md + launch.md. Base 4850d7a (v0.66.0).
</objective>

<context>
- plugins/devflow/scripts/flow-plan-lint.py, plugins/devflow/skills/flow-plan/SKILL.md (step 3),
  plugins/devflow/references/plan-format.md (line 3 and line 22), tests/test_one_off_routing.py,
  .planning/TODOS.md line 6, changes/README.md, docs/releasing.md.
- Do NOT edit CHANGELOG.md, any manifest `version`, changes/tune-plans-and-tests.md (released
  fragment = history), or historical .planning/quick/0NN-*.md / phases files.
- STATE.md: only what the executor contract itself does (Position/Session + at most one Decisions bullet).
- No new test files, hooks, skills, workflows. No `.bak` files.
</context>

<tasks>
<task type="auto">
  <name>Task 1: remove the guard from flow-plan-lint.py</name>
  <files>plugins/devflow/scripts/flow-plan-lint.py</files>
  <action>Delete: the usage line `flow-plan-lint.py <phase-dir> --plan-count [--adding N]` (line 5); the whole "Plan-count guard (...)" docstring paragraph (lines 33-37) and its trailing blank line so the docstring flows from R11 to "Fail-closed per conventions.md"; the comment `# The plan-count guard's thresholds live here and nowhere else.` and both `GUARD_MAX_*` lines (keep `LITE_MAX_BYTES = 16384` exactly); the whole `plan_count()` function; the `--plan-count` and `--adding` argparse arguments; in main(), the `if args.plan_count:` block, the `result["plan_count"] = ...` line, and the `if result.get("plan_count", ...)` print block. KEEP `read_config()` (R8 uses it) and every R8 line byte-for-byte. Keep two blank lines between top-level defs.</action>
  <verify>`python3 -c "import ast,sys;ast.parse(open('plugins/devflow/scripts/flow-plan-lint.py').read())"` exits 0; `grep -n -i -E 'plan.count|GUARD_|adding' plugins/devflow/scripts/flow-plan-lint.py` prints nothing; `grep -n 'LITE_MAX_BYTES = 16384' plugins/devflow/scripts/flow-plan-lint.py` hits; `git diff -U0 plugins/devflow/scripts/flow-plan-lint.py | grep -E '^[-+].*(LITE_MAX|read_config|R8)'` prints nothing; `python3 -m unittest tests.test_flow_plan_lint -v` OK.</verify>
  <done>Guard gone; R8 and read_config untouched; lint tests pass.</done>
</task>

<task type="auto">
  <name>Task 2: drop the caller and the Split signals paragraph</name>
  <files>plugins/devflow/skills/flow-plan/SKILL.md, plugins/devflow/references/plan-format.md</files>
  <action>flow-plan SKILL.md step 3: delete from "first run the plan-count guard" through "The step 4 lint prints the same line once the plans exist. " so the step reads `3. **Plan**: spawn `flow-planner` with the phase's ROADMAP row ...` (rest of the line unchanged). plan-format.md: delete the whole line 22 paragraph starting `**Split signals**` and the blank line before it (so the "Execution-only assertion" paragraph is followed by one blank line then `## Post-merge (deploy)`). Do not touch line 3 (it already states the three split reasons, flow-split-plan.py as the tool, "never a reason to split", and the lite hard cap). Then `grep -rn -i -E 'soft.target|split signal|>4 tasks|>5 files|more than 4 tasks|plan.count' plugins docs README.md AGENTS.md CLAUDE.md site/src 2>/dev/null` and fix any hit the same way (size-chasing wording only; leave R8 wording alone).</action>
  <verify>`grep -n -i -E 'split signals|soft target|plan-count' plugins/devflow/references/plan-format.md plugins/devflow/skills/flow-plan/SKILL.md` prints nothing; `grep -c 'Split only for (a) a real wave' plugins/devflow/references/plan-format.md` prints 1; `grep -n '3. \*\*Plan\*\*: spawn `flow-planner`' plugins/devflow/skills/flow-plan/SKILL.md` hits; `python3 scripts/check-links.py` and `bash scripts/budget-count.sh --check` exit 0.</verify>
  <done>No caller runs the guard; plan-format.md states the split rule once, on line 3.</done>
</task>

<task type="auto">
  <name>Task 3: remove the guard's tests, close its TODO, add the fragment</name>
  <files>tests/test_one_off_routing.py, .planning/TODOS.md, changes/plan-warnings-cleanup.md</files>
  <action>tests/test_one_off_routing.py: delete `test_flow_plan_runs_the_guard_before_planning`, `test_thresholds_live_only_in_the_script`, the whole `PlanCountGuard` class, the `SCRIPT` and `INFO` constants, and the imports/sys.path line that only they used (json, subprocess, tempfile, sys.path insert + `from test_flow_plan_lint import git, plan`) — keep whatever `test_flow_new_routes_one_off_jobs_to_lite` still needs (unittest, Path, ROOT, PLUGIN, read). Module docstring becomes: `"""One-off job routing (/flow-new). The routing is prompt text, so it is checked as text."""`. Do not change `test_flow_new_routes_one_off_jobs_to_lite`. .planning/TODOS.md line 6: replace the whole line with `- [x] 2026-12-01 | Lint config-read ordering in the old project-wide plan guard (MOOT: quick 022 removed that guard) | Nothing left to fix.` changes/plan-warnings-cleanup.md: line 1 `bump: minor`, line 2 one bullet: `Plan warnings cleanup: the project-wide plan guard in \`flow-plan-lint.py\` (21+ plans, or 5+ phases on a lite/one-off job) is gone with its flags and its \`/flow-plan\` step-3 run - it counted executed plans too, so every medium project tripped it. \`plan-format.md\` drops its size-based split list; a phase splits only for a real wave, a checkpoint/discovery boundary, or a plan too big for one executor session. The lite tier's 16384-byte hard cap (lint R8) is unchanged.` Tier: behavior (a CLI flag is removed) — run the full suite.</action>
  <verify>`python3 -m unittest discover -s tests -v` OK; `python3 scripts/validate-plugin.py`, `python3 scripts/check-links.py`, `bash scripts/budget-count.sh --check` exit 0; `python3 site/build.py --check` exits 0 (if it fails only because site content changed, run `python3 site/build.py` and include site/public in the commit); `python3 scripts/next-release.py` previews 0.67.0; the must_haves git grep prints nothing.</verify>
  <done>Suite green; fragment present; zero stale hits outside CHANGELOG, history .planning files and the released tune-plans-and-tests fragment.</done>
</task>
</tasks>
