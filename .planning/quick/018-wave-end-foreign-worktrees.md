<!-- .planning/quick/018-wave-end-foreign-worktrees.md -->
---
phase: quick-018
plan: 01
wave: 1
depends_on: []
files_modified:
  - plugins/devflow/scripts/flow-land.py
  - tests/test_flow_land.py
  - plugins/devflow/skills/flow-execute/SKILL.md
  - plugins/devflow/references/conventions.md
  - changes/wave-end-foreign-worktrees.md
files_new:
  - changes/wave-end-foreign-worktrees.md
autonomous: true
requirements: [WE-01 foreign worktrees/branches never block wave-end, WE-02 wave-spawned leftovers still block, WE-03 old state files fall back to flow-task/* naming, WE-04 .planning-only HEAD move is recoverable at wave-end only]
must_haves:
  truths:
    - "after wave-start, a worktree on a new branch `jbrianfrancis-ir/deferred-todos` cut from main (Orca-style) does not make wave-end fail; wave-end exits 0 and deletes devflow-wave.json"
    - "a leftover worktree whose branch is flow-task/*, or any worktree/branch recorded via `register`, still makes wave-end exit 1 (leftover-worktree / leftover-branch) and devflow-wave.json remains"
    - "a devflow-wave.json with no wave_worktrees/wave_branches fields: foreign worktree -> wave-end 0; leftover flow-task/* branch or worktree -> wave-end 1"
    - "wave-end tolerates HEAD moved past expected_head only when expected_head is an ancestor of HEAD and `git diff --no-renames --name-only expected_head HEAD` lists only .planning/ paths; leak-check and land still report that same move as a leak"
    - "a mid-wave commit touching a product file still fails wave-end as a leak"
  artifacts: [plugins/devflow/scripts/flow-land.py, tests/test_flow_land.py, changes/wave-end-foreign-worktrees.md]
  key_links: ["flow-execute SKILL step 2.2 -> flow-land.py register -> wave-end leftover rule"]
---

<objective>
`flow-land.py wave-end` counts as leftovers only what the wave itself spawned, never an Orca,
human, or other-tool worktree or branch created during the wave. Also make a `.planning/`-only
commit that landed before the close recoverable at `wave-end`, and make the skill order explicit:
STATE/JOURNAL/usage commits happen only after `wave-end` exits 0.
</objective>

<context>
- Root cause (origin/main 312fbf9): `cmd_wave_end` flags any branch `flow-task/*` OR not in the
  wave-start `branches` snapshot, and any worktree path not in the wave-start `worktrees` snapshot.
  So an Orca worktree on `jbrianfrancis-ir/deferred-todos` made mid-wave blocks the close.
- `leak_findings` fails if HEAD != expected_head. An orchestrator that commits STATE.md before
  wave-end succeeds can never re-run wave-end successfully, even after the real leftover is gone.
- House style: `finding(kind, detail, paths)`, one JSON object, exit 0/1, fail-closed
  `CouldNotCheck` (see `baseline_of` for how a malformed optional field is handled).
- Tests: `tests/test_flow_land.py` Fixture style (real git repos, subprocess). `tests/test_flow_execute_skill.py`
  asserts each step marker in flow-execute SKILL.md occurs EXACTLY ONCE — e.g. "`wave-end --repo <main checkout>`",
  "flow-land.py wave-start --repo <main checkout>", "`leak-check --repo <main checkout>`". Do not repeat those strings.
- Budget: `bash scripts/budget-count.sh --check`, prompt_lines 3462 / cap 4548. Do not raise caps. SKILL.md
  steps are long single lines — extend sentences in place rather than adding lines.
- ARCHITECTURE.md: stdlib only, no new deps; shipped edits need one `changes/<slug>.md` fragment.
  Do not edit CHANGELOG.md or any manifest version.
</context>

<tasks>
<task type="auto">
  <name>Task 1: register subcommand + new wave-end leftover rule + .planning-only recovery, tests first</name>
  <files>tests/test_flow_land.py, plugins/devflow/scripts/flow-land.py</files>
  <action>
TESTS FIRST. In tests/test_flow_land.py, add a Fixture helper `foreign(name="jbrianfrancis-ir/deferred-todos")`
that runs `git worktree add -q -b <name> <root>/orca-<last path segment> main` (an Orca-style worktree cut from main,
not by the wave) and returns the path; and `register(worktree, branch=None)` that calls
`self.run("register", "--worktree", str(worktree), *(["--branch", branch] if branch else []))`.
Add to WaveEndTest (names are suggestions; behaviour is binding):
  a. test_ignores_a_foreign_orca_worktree: wave-start; foreign(); wave-end -> 0, no findings, state file gone.
  b. test_ignores_an_unregistered_foreign_branch: REPLACES test_fails_on_any_branch_the_wave_created (delete that
     test — it pinned the bug): wave-start; `git branch worktree-agent-x`; wave-end -> 0.
  c. test_fails_on_a_registered_leftover_branch: wave-start; `git branch worktree-agent-x`; register a task worktree
     (fx.task("01-01", ...)) with --branch worktree-agent-x; land 01-01 WITHOUT --host-branch; wave-end -> 1 with
     leftover-branch paths == ["worktree-agent-x"].
  d. test_fails_on_a_registered_leftover_worktree_then_passes_after_land: wave-start; wt = fx.task("01-01",[("a.txt","a\n")]);
     register(wt, "flow-task/01-01"); wave-end -> 1 with leftover-worktree containing str(wt) and state kept;
     land 01-01 -> 0; wave-end -> 0, state gone.
  e. test_fails_on_a_registered_worktree_on_a_non_task_branch: wave-start; `git worktree add -q -b worktree-agent-y <root>/agent-y HEAD`;
     register it (no --branch); wave-end -> 1 leftover-worktree; then `git worktree remove` it AND `git branch -D worktree-agent-y`;
     wave-end -> 0.
  f. Backward compat (state written before the new fields): helper that deletes "wave_worktrees"/"wave_branches"
     from the state JSON if present. test_old_state_ignores_foreign_worktrees: wave-start; strip; foreign(); wave-end -> 0.
     test_old_state_still_fails_on_a_task_worktree: wave-start; strip; fx.task("01-01",[...]); wave-end -> 1 with both
     leftover-branch ["flow-task/01-01"] and leftover-worktree containing the path.
  g. test_a_planning_only_commit_before_close_is_recoverable (NEW behaviour — will not fail pre-fix for the foreign part
     only; it fails pre-fix on HEAD moved): wave-start; wt = fx.task("01-01",[...]); land 01-01; then a second task
     wt2 = fx.task("01-02", [...]) left unlanded (cut at the CURRENT head is fine — it is a flow-task leftover);
     fx.commit(".planning/STATE.md", "Position: done\n", "chore(flow): position") — the early STATE commit;
     wave-end -> 1, kinds contain leftover-worktree and leftover-branch but NOT leak; state kept.
     Remove the leftover (`git worktree remove --force wt2`, `git branch -D flow-task/01-02`); wave-end -> 0, state gone.
     Also assert `leak-check` right after the STATE commit returns 1 with "HEAD moved" (leak-check stays strict).
  h. test_a_planning_only_commit_with_a_foreign_worktree_removed: wave-start; foreign(); commit .planning/STATE.md;
     `git worktree remove` the foreign one; wave-end -> 0.
  i. test_a_product_commit_mid_wave_still_leaks_at_wave_end: wave-start; fx.commit("src/app.py","x\n","feat: oops");
     wave-end -> 1 with "leak" in kinds and a "HEAD moved" detail; state kept.
  j. test_a_mixed_commit_still_leaks: one commit touching BOTH .planning/STATE.md and README.md -> wave-end 1 leak.
  k. test_a_rename_out_of_planning_still_leaks: before wave-start commit `.planning/x.md`; wave-start; `git mv .planning/x.md
     src/x.md` + commit -> wave-end 1 leak (the --no-renames guard).
  l. test_a_rewound_head_still_leaks: wave-start; land a task; `git reset -q --hard <wave_base>` then commit only
     .planning/STATE.md -> wave-end 1 leak (expected_head not an ancestor).
Add class RegisterTest:
  - registers worktree (realpath) and branch into state["wave_worktrees"]/["wave_branches"], idempotent (twice -> one entry).
  - no-wave: register without wave-start -> 1, kinds ["no-wave"].
  - refuses the main checkout as --worktree (kind "usage"), an unregistered path (kind "unregistered-worktree"),
    a nonexistent --branch (kind "no-branch"), the feature branch flow/demo or main as --branch (kind "usage").
  - land: also confirm land of a REGISTERED task leaves wave-end green (covered by d).
Update test_fails_on_a_leftover_task_worktree: insert `self.fx.register(wt)` BEFORE the `branch -m` rename (a renamed-away
task worktree is caught by the ledger, not the snapshot); keep every assertion unchanged.
Also in LandTest.test_happy_path...: no change needed. Keep test_fails_on_a_leftover_task_branch and
test_fails_on_a_task_branch_even_when_recorded_at_wave_start unchanged.

RUN the new tests against the UNCHANGED script and save the output to the SUMMARY (expect a, b, f-foreign, h, g fail
pre-fix; register-dependent tests error because the subcommand is missing).

THEN the fix in plugins/devflow/scripts/flow-land.py:
  - wave-start also writes `"wave_worktrees": [], "wave_branches": []` (keep writing the existing `worktrees`/`branches`
    snapshots and keep them required in read_state — older readers depend on them).
  - helper `wave_ledger(state, key)`: `state.get(key, [])`; must be a list of str else CouldNotCheck(f"wave state {key} is not a list of strings").
  - `cmd_register(repo, args)`: read_state None -> no-wave. wt = realpath(args.worktree); wt == repo -> usage ("the main
    checkout is never a wave worktree"); wt not in worktrees(repo) -> unregistered-worktree. If --branch: rev(refs/heads/<b>)
    None -> no-branch; b == state["branch"] or b in protected_branches(repo) -> usage. Append (dedupe) to ledgers,
    write_state, return [], {"wave_worktrees": [...], "wave_branches": [...]}. Wire into COMMANDS and argparse
    (`--worktree` required, `--branch` optional).
  - `leak_findings(repo, state, planning_moves_ok=False)`: when HEAD != expected_head and planning_moves_ok, call
    `planning_only_move(repo, expected, head)`: head None -> False; `git merge-base --is-ancestor expected head`
    rc 0 -> continue, rc 1 -> False, other -> CouldNotCheck; `git diff --no-renames --name-only expected head`; return
    all(p.startswith(".planning/") for p in names). True -> no HEAD-moved finding. Only cmd_wave_end passes True.
  - cmd_wave_end leftovers: branches = sorted(b for b in now if b.startswith(TASK_PREFIX) or b in wave_branches);
    worktrees = sorted(p for p, w in worktrees(repo).items() if p != repo and ((w["branch"] or "").startswith(TASK_PREFIX)
    or p in wave_worktrees)). Detail strings: "branches the wave spawned remain" / "worktrees the wave spawned remain".
    Remove the snapshot set-difference entirely.
  - Docstring: add the `register` line ("record a worktree (and optional branch) the wave just spawned in the wave state;
    a ledger only — land stays the cleanup authority"), rewrite the wave-end line to the new rule (flow-task/* + registered;
    never the main checkout or anything unregistered and not flow-task/*; a HEAD move limited to .planning/ on top of
    expected_head is tolerated here only — leak-check and land stay strict). Update the wave-start line (snapshot kept
    for compatibility, no longer used to judge leftovers).
Tier: behavior — run the full flow_land suite.
  </action>
  <verify>python3 -m unittest tests.test_flow_land -v</verify>
  <falsify>Plant: in cmd_wave_end restore the snapshot set-difference for worktrees (`extra = sorted(set(worktrees(repo)) - set(state["worktrees"]))`): test a must fail. Revert. Plant: drop the `startswith(TASK_PREFIX)` worktree clause: test f-task-worktree must fail. Revert. Plant: pass planning_moves_ok=True from leak-check: test g's leak-check assertion must fail. Revert. Record the three plant lines and failing test names in the SUMMARY. Do not commit any plant.</falsify>
  <done>All flow_land tests pass; the removed test is replaced by b/c; NoPushTest still passes.</done>
</task>

<task type="auto">
  <name>Task 2: skill + conventions wording (register call, new leftover rule, STATE only after wave-end)</name>
  <files>plugins/devflow/skills/flow-execute/SKILL.md, plugins/devflow/references/conventions.md</files>
  <action>
flow-execute SKILL.md step 2.2: append to the existing paragraph (no new lines) — after spawning, for every worktree
the wave created run `python3 {devflow_root}/scripts/flow-land.py register --repo <main checkout> --worktree <path> --branch <branch>`:
Claude native → the worktree path and host branch the Agent result reports; Codex/cross-provider → right after your
`git worktree add`, with `--branch flow-task/<NN-MM>`. A register finding is BLOCKED.
Step 2.6: rewrite the leftover sentence to: a leftover registered worktree or branch, any `flow-task/*` branch or worktree,
or a land lock fails it (BLOCKED, never a warning); worktrees and branches the wave did not spawn (Orca, the human,
other tools) are ignored. Then: "Only after it exits 0 rewrite STATE's Position and make the usage/JOURNAL commits;
a failing close leaves STATE.md untouched." Add one clause: a `.planning/`-only commit made too early is tolerated by
the close (only there — leak-check and land still refuse it), so re-run it once the real leftover is cleared; never
delete `devflow-wave.json` by hand. Keep every existing step marker string exactly once (tests/test_flow_execute_skill.py).
conventions.md line "Cleanup is part of landing": replace "A leftover task worktree, `flow-task/*` branch, or other branch
created during the wave fails `wave-end`" with the new rule (registered or `flow-task/*` worktree/branch; foreign ones ignored).
Line "Relation to workstreams": replace "`wave-end` counts every branch and worktree the wave did not start with" with
the fact that `wave-end` counts only what the wave registered or named `flow-task/*`, and keep the "don't create or drop
workstreams mid-wave" advice only if still justified (it no longer blocks wave-end — say workstreams created mid-wave are
ignored by it; dropping one is still a human gate). Keep each edit within its existing line.
Tier: small — run targeted tests.
  </action>
  <verify>python3 -m unittest tests.test_flow_execute_skill tests.test_flow_land -v && python3 scripts/check-links.py && bash scripts/budget-count.sh --check</verify>
  <falsify>Duplicate the marker "`wave-end --repo <main checkout>`" in step 2.6 temporarily: test_every_step_is_present must fail. Revert.</falsify>
  <done>Wording matches the code; prompt_lines does not rise above 3462 + (lines you strictly had to add, ideally 0); budget check green.</done>
</task>

<task type="auto">
  <name>Task 3: release fragment + full smoke</name>
  <files>changes/wave-end-foreign-worktrees.md</files>
  <action>Create `changes/wave-end-foreign-worktrees.md`: first line `bump: patch`, then one release-note bullet
(format of changes/orca-worktree.md): wave-end now counts only worktrees/branches the wave registered (new
`flow-land.py register`) or named `flow-task/*`, so Orca/human worktrees no longer block the close; older wave state falls
back to `flow-task/*` naming; a `.planning/`-only commit made before the close no longer strands the wave (wave-end only;
leak-check and land stay strict); flow-execute writes STATE only after wave-end exits 0. Then run the ARCHITECTURE Smoke and
`python3 scripts/check-change-fragment.py` and `python3 scripts/next-release.py` (preview).</action>
  <verify>python3 scripts/validate-plugin.py && python3 -m unittest discover -s tests && python3 scripts/check-links.py && python3 site/build.py --check && bash scripts/budget-count.sh --check && python3 scripts/check-change-fragment.py</verify>
  <falsify>Move the fragment out of changes/ and run check-change-fragment.py: it must report the missing fragment. Restore.</falsify>
  <done>Smoke exits 0 on all; exactly one new fragment.</done>
</task>
</tasks>
