<!-- .planning/quick/017-orca-worktree.md -->
---
phase: quick-017
plan: 01
wave: 1
depends_on: []
files_modified:
  - plugins/devflow/scripts/flow-orca.py
  - tests/test_flow_orca.py
  - plugins/devflow/references/conventions.md
  - plugins/devflow/skills/flow-new/SKILL.md
  - plugins/devflow/skills/flow-execute/SKILL.md
  - plugins/devflow/skills/flow-harden/SKILL.md
  - plugins/devflow/skills/flow-quick/SKILL.md
  - docs/parallel-work.md
  - README.md
  - changes/orca-worktree.md
files_new:
  - plugins/devflow/scripts/flow-orca.py
  - tests/test_flow_orca.py
  - changes/orca-worktree.md
autonomous: true
requirements: [ORCA-01 detect, ORCA-02 create+enter, ORCA-03 worktreeinclude, ORCA-04 outside-Orca unchanged, ORCA-05 docs]
must_haves:
  truths:
    - "outside Orca (no ORCA_WORKTREE_ID / ORCA_TERMINAL_HANDLE, no DEVFLOW_ORCA=1) `flow-orca.py detect` reports mode in-place, and the four skills still carry today's in-place branch command unchanged"
    - "in an Orca primary checkout `flow-orca.py create` runs exactly `<cli> worktree create --name <slug> --branch flow/<slug> --base-branch <base> --json` from the repo root"
    - "create resolves the new worktree path from Orca's JSON (UNC \\\\wsl.localhost\\<distro>\\… translated) or, failing that, from `git worktree list --porcelain` by branch; a path git does not list is never returned"
    - "untracked files matching .worktreeinclude (default `.env`, `.env.*`) are copied into the new worktree without overwriting and are reported by name only — no file content reaches stdout or stderr"
    - "the four skills route through one contract section (conventions.md → Orca worktrees): Claude Code moves the session with EnterWorktree path=<path>; a refused move or a host without EnterWorktree ends in GATE naming the path"
  backstop_truths:
    - "Orca sidebar following an EnterWorktree move is recorded as untested, not claimed"
  artifacts: [plugins/devflow/scripts/flow-orca.py, tests/test_flow_orca.py, changes/orca-worktree.md]
  key_links: ["flow-new/flow-execute/flow-harden/flow-quick → conventions.md#orca-worktrees → scripts/flow-orca.py"]
---

<objective>
When DevFlow runs in an Orca primary checkout, cut work into an Orca-managed worktree
(`orca worktree create`) and move the session there, instead of `git checkout -b` in the primary
checkout. Outside Orca nothing changes.
</objective>

<context>
- .planning/ARCHITECTURE.md — law: Python 3 stdlib only, no new dependencies; shipped edits need a `changes/<slug>.md` fragment; docs are pointers, not copies.
- plugins/devflow/scripts/flow-land.py — house style to copy: argparse subcommands, `finding(kind, detail, paths)`, one JSON object on stdout, exit 0 ok / 1 findings, fail-closed `could-not-check`.
- tests/test_flow_undo.py — house test style: throwaway git repos, `GIT_ENV` isolation, drive the script as a subprocess.
- plugins/devflow/references/conventions.md → "Git workflow" and "Parallel workstreams" (`.env*` handled by name only, never contents).

**Live evidence (2026-12-02, Orca CLI on Windows driven from WSL Ubuntu, `orca serve`, throwaway repo /tmp/orca-devflow-probe):**
- Env NAMES set inside an Orca terminal include `ORCA_WORKTREE_ID`, `ORCA_TERMINAL_HANDLE`, `ORCA_WORKSPACE_ID`, `ORCA_CLI_COMMAND` (=`orca-ide`, on PATH inside the terminal; plain `orca` is NOT on PATH there), `ORCA_WSL_CLI_DIR`, plus `ORCA_AGENT_HOOK_TOKEN` (a secret — never read or print values of ORCA_* other than ORCA_CLI_COMMAND).
- `orca worktree current --json` → `result.worktree.isMainWorktree: true` in the primary checkout. Git's own check agrees: `git rev-parse --git-dir` == `--git-common-dir` only in the main worktree. Use the git check (offline, no runtime needed).
- `orca worktree create --name probe-slug --branch flow/probe-slug --base-branch dev --json` → exit 0, `{"ok":true,"result":{"worktree":{"path":"\\\\wsl.localhost\\Ubuntu\\home\\brianf\\orca\\workspaces\\orca-devflow-probe\\probe-slug","branch":"refs/heads/flow/probe-slug","isMainWorktree":false,"baseRef":"dev","git":{"path":"<same>","branch":"<same>"},…},"warnings":[]}}`. `git worktree list` shows it as `/home/brianf/orca/workspaces/orca-devflow-probe/probe-slug [flow/probe-slug]`. So the JSON path is a Windows UNC path that must be translated (`\\wsl.localhost\<distro>\a\b` and `\\wsl$\<distro>\a\b` → `/a/b`).
- Orca's help: "a taken name gets a numeric suffix" — an existing `flow/<slug>` would silently become `flow/<slug>-N`. Never call create for a branch that already exists.
- Without `.worktreeinclude`, Orca copied only tracked files (untracked `.env` absent). With a committed `.worktreeinclude` (`.env`, `.env.*`) Orca copied `.env` byte-identical. DevFlow's copy is therefore a no-overwrite backstop.
- Claude Code `EnterWorktree` with `path` accepts any path in `git worktree list`; for a path outside `.claude/worktrees/` it asks the user for permission ("Enter the worktree at …? This moves the session's working directory…") and a headless `claude -p` run is refused. Moving after approval and Orca's sidebar following the move are UNTESTED.
</context>

<tasks>
<task type="auto">
  <name>Task 1: flow-orca.py detect + create, with tests</name>
  <files>plugins/devflow/scripts/flow-orca.py, tests/test_flow_orca.py</files>
  <action>Stdlib-only script, docstring in flow-land.py style. Output one JSON object; exit 0 ok, 1 findings, 2 usage.
`detect --repo R`: override `DEVFLOW_ORCA` (`1` force on, `0` force off, any other value → finding `bad-override`). Unset → orca = `ORCA_WORKTREE_ID` or `ORCA_TERMINAL_HANDLE` present (names only). primary = realpath of `git rev-parse --absolute-git-dir` == realpath of `--git-common-dir` (resolve relative common dir against R). cli = `shutil.which(ORCA_CLI_COMMAND)` if that var is set, else `shutil.which("orca")`. Emit `{"orca":bool,"primary":bool,"source":"override|env|none","cli":path|null,"mode":"orca-worktree"|"in-place","findings":[]}`; mode is orca-worktree only when orca and primary. orca+primary with no cli → finding `no-orca-cli` (exit 1; remediation: put the Orca CLI on PATH or set DEVFLOW_ORCA=0). A git failure → `could-not-check`.
`create --repo R --slug S --base B`: slug must match `^[a-z0-9][a-z0-9._-]{0,57}$`. Re-run detect; mode must be orca-worktree else finding `not-orca-primary`. Base must resolve (`B` or `origin/B` as a commit) else `bad-base`. If `refs/heads/flow/S` exists: a worktree holding it → return that path (`"existing": true`, no Orca call); none → finding `branch-exists` (Orca would suffix it; remediation: check it out yourself or DEVFLOW_ORCA=0). Else run `[cli, "worktree","create","--name",S,"--branch","flow/S","--base-branch",B,"--json"]` with cwd=R toplevel, timeout 300; non-zero/timeout → `orca-failed` with stderr tail. Parse stdout JSON defensively: path from the first present of result.worktree.path, result.worktree.git.path, result.path, worktree.path, path, worktreePath; branch likewise (strip `refs/heads/`). Translate UNC WSL paths. A reported branch ≠ flow/S → `branch-renamed`. Accept the JSON path only if `git worktree list --porcelain` lists it on refs/heads/flow/S; else fall back to the worktree listed on that branch (`path_source` = `orca-json` | `git-worktree-list`); neither → `worktree-not-found`. Then copy: patterns from `<toplevel>/.worktreeinclude` if present else `.env`, `.env.*`; list with `git ls-files -z --others --ignored --exclude-from=<file>` (or `-x` per default pattern); `shutil.copy2(follow_symlinks=False)` each into the worktree, making parent dirs, skipping (`kept`) any that already exist. Report `copied`/`kept` names. Never read or print file contents.
Tests (`tests/test_flow_orca.py`): a stub CLI written into a temp bin dir on PATH, selected via `ORCA_CLI_COMMAND=<stubname>`; the stub records argv to a file, runs `git worktree add -b <branch> <dir> <base>` and prints JSON per a mode env var (`unc` = the live shape above with the UNC form of its real path, `oddkeys` = no known keys, `rename` = branch flow/S-2, `fail` = exit 1). Cover: detect in-place with no Orca env; detect orca-worktree with ORCA_WORKTREE_ID in a primary; detect in-place from a linked worktree; DEVFLOW_ORCA=0 wins over env; bogus override; no-orca-cli; create exact argv; UNC path translated; oddkeys falls back to git list; rename finding; fail finding; branch-exists finding; existing worktree reuse; .env copied, existing file kept, a planted secret value absent from stdout+stderr; .worktreeinclude honored; create refuses outside Orca. Tier: behavior.</action>
  <verify>python3 -m unittest tests.test_flow_orca -v</verify>
  <falsify>Make the UNC translation return the input unchanged: the UNC test must fail (path_source becomes git-worktree-list or path mismatches). Revert.</falsify>
  <done>All tests pass; the script uses only the stdlib.</done>
</task>

<task type="auto">
  <name>Task 2: contract section + four skill routes</name>
  <files>plugins/devflow/references/conventions.md, plugins/devflow/skills/flow-new/SKILL.md, plugins/devflow/skills/flow-execute/SKILL.md, plugins/devflow/skills/flow-harden/SKILL.md, plugins/devflow/skills/flow-quick/SKILL.md, tests/test_flow_orca.py</files>
  <action>Add `## Orca worktrees` to conventions.md after "Git workflow": when a skill would create `flow/<slug>` off the base, first run `python3 {devflow_root}/scripts/flow-orca.py detect --repo .`; `in-place` → branch exactly as before; `orca-worktree` → `create --repo . --slug <slug> --base <git.base, or the base flow-new resolved>`, then Claude Code: EnterWorktree `path: <path>` (user approves the move; refused or headless → `FLOW: GATE | worktree ready at <path> | next: open it in Orca and re-run <command>`); Codex/Copilot have no EnterWorktree → that same GATE. Findings → BLOCKED naming them. State: detection signal (ORCA_WORKTREE_ID/ORCA_TERMINAL_HANDLE + git main-worktree check), override DEVFLOW_ORCA=1|0, CLI from ORCA_CLI_COMMAND else `orca`, primary checkout stays on base, uncommitted changes stay behind, `.worktreeinclude` (Orca honors it; flow-orca copies missing matches as a backstop, by name only, default `.env` `.env.*`), and that sidebar-follow is unverified. In each skill, at its branch-creation point add one clause pointing at `{devflow_root}/references/conventions.md` → Orca worktrees, keeping the existing in-place text verbatim (flow-new: `git checkout -b flow/<project-slug> <base>`). flow-harden and flow-quick gain: "on the base branch → create the feature branch per conventions.md (Orca worktrees in an Orca primary checkout)". Add a test that each of the four skills names `flow-orca.py` or `Orca worktrees` and that flow-new still contains `git checkout -b flow/<project-slug> <base>`. Tier: small.</action>
  <verify>python3 -m unittest tests.test_flow_orca -v && python3 scripts/check-links.py</verify>
  <falsify>Delete the Orca clause from flow-quick/SKILL.md: the skill-route test fails. Revert.</falsify>
  <done>Contract stated once; skills point at it; links resolve.</done>
</task>

<task type="auto">
  <name>Task 3: docs, fragment, full smoke</name>
  <files>docs/parallel-work.md, README.md, changes/orca-worktree.md</files>
  <action>docs/parallel-work.md: short `## Orca` section — what changes in an Orca primary checkout, the override, `.worktreeinclude`, link to conventions.md → Orca worktrees (pointer, not a copy). README.md: one line in the parallel row or nearby pointing at it. `changes/orca-worktree.md`: `bump: minor` then one release-note bullet. Run the ARCHITECTURE Smoke command.</action>
  <verify>python3 scripts/validate-plugin.py && python3 -m unittest discover -s tests && python3 scripts/check-links.py && python3 site/build.py --check && bash scripts/budget-count.sh --check</verify>
  <falsify>Remove changes/orca-worktree.md and run `python3 scripts/check-change-fragment.py` against origin/main: it must report the missing fragment. Restore.</falsify>
  <done>Smoke exits 0 on all five.</done>
</task>
</tasks>
