# DevFlow conventions

Base principles applied to every project unless `.planning/ARCHITECTURE.md` overrides them.

## Prose for people
DevFlow writes prose for people at about 80% of ASD-STE100 (Simplified Technical English). Use short active sentences. Put one idea in each sentence. Use plain verbs: use, not utilize; start, not commence. Keep technical names. Define each name once.

Apply this rule only to prose for people. It covers four places:
- `PROJECT.md`: What, Core value, and Out of scope.
- A plan: objective, action, and done.
- A SUMMARY body: the short prose, not the frontmatter.
- A requirement: the behavior sentence and the accept text.

Do not apply it to frontmatter, REQ ids, file paths, commands, or architecture pins. Do not add an English linter, a CI check, or a build failure for style. Do not rewrite existing planning docs to match this rule. The rule governs new prose that DevFlow writes.

## Code layout
Application and library code lives under `src/` off the repo root; **tests live under `tests/`** off the repo root. Keep config, docs, `.planning/`, CI, and tooling at the root. Planner: task `<files>` paths go under `src/` for code and `tests/` for tests. Executor: create code in `src/` and tests in `tests/`; never scatter either at the repo root. (An ecosystem with a firm different idiom may override this in ARCHITECTURE.md; absent that, use `src/` and `tests/`.)

## Dependency versions
**`.planning/ARCHITECTURE.md` records the major version only** — `.NET 11`, `Aspire 17.x`, `EF Core 11.x`, `Node 26 LTS`, `React 19.x`, `TypeScript 5.x`. The exact version lives in one place: the manifest or lockfile that resolves it (`*.csproj`, `Directory.Packages.props`, `global.json`, `package.json` + its lockfile, `pyproject.toml` + its lockfile, `go.mod`, ...). Writing the same number into a doc gives it two sources of truth, and the doc copy goes stale on the next routine patch.

- **Within-major (minor/patch) changes are routine.** The manifest moves; ARCHITECTURE.md does not. No doc edit, no deviation entry, no drift finding, no warning. This holds for every framework and library — .NET SDK/runtime, Aspire, EF Core, Node, React, Vite, TypeScript, test frameworks — not just Aspire. Never edit ARCHITECTURE.md "to match" a patch bump.
- **A major change is the only version event.** A manifest whose major differs from the major ARCHITECTURE.md records (e.g. doc `Aspire 13.x`, AppHost on `17.0.0`), or a proposed bump that crosses a major, is a `checkpoint:decision` with the changelog/breaking-changes link. After approval, the doc's major changes — that is the one version edit ARCHITECTURE.md ever needs.
- **No `latest`, no floating range that can cross a major**, and no silent substitutes. Resolve a concrete within-major version from the package feed, never from a doc or this file.
- **Aspire within-major updates apply automatically** (e.g. 17.0.0 → 17.0.1, 17.0 → 17.1 — illustrative): bump the package refs, leave ARCHITECTURE.md alone. A major Aspire bump (13 → 17) needs user approval. Mechanics in `aspire.md`.
- **A legacy exact pin** (`Aspire 13.6.2` in an older ARCHITECTURE.md) reads as its major (`13.x`). It is not a target: do not bump it to match, and do not flag the manifest for being newer within that major. Normalizing it to major-only is fine when the human asks or the file is being edited anyway.
- **A deliberate exact pin** is the one exception, and it must say why — e.g. `EF Core 11.0.3 (exact: 11.0.4 regression, issue #123)`. Only a pin carrying an `exact:` reason binds below the major; moving it is a `checkpoint:decision`.

- **Minor/patch revision bumps are not a dependency gate either.** Upgrading an existing dependency within its major (for `0.x` the minor is the major) needs no prompt, no DECISIONS.md entry, and no separate PR — it can go into an existing PR. `dependency-guard.py`, when installed, lets exactly that through. A new dependency, a removal-and-replace, a major bump, a downgrade, a pre-release, a widened or changed range operator, an unreadable version, or a changed source/registry is still the dependency gate in `autonomy.md`.

## Dead code
When a change supersedes an old code path, **delete the old path in the same change** — never leave both alive "just in case". The only reason to keep one is a **named contract**: public API, CLI surface, config/data format, security boundary, or observed production traffic still on it. Keeping a superseded path is a logged deviation naming that contract, plus a removal note in `.planning/LEARNINGS.md` so it doesn't outlive the reason.

## Safety guards in scripts and tests
A script or test setup you write that deletes recursively, resets or drops a DB, migrates down, deploys or destroys follows `safety-checks.md`. Use `${VAR:?}`, `set -euo pipefail` and a realpath inside-root check on deletes. Test setup stops when the DB host is not local. Print one `WARNING:` line that names the target and what gets destroyed before you act.

## Git workflow — branch → origin → PR upstream
- **Base branch**: `dev` if it exists (locally or on a remote), else `main`. Resolved once at `/flow-new` and recorded in `.planning/config.json` under `git`.
- **Never commit to the base branch.** All code changes land on a feature branch cut from the base: `flow/<slug>` (project, phase, or task slug).
- **Push to `origin`** (your working remote / fork) as work completes — origin always mirrors the feature branch.
- **Integrate by pull request against `upstream`** (the canonical repo), targeting its base branch. If there is no separate `upstream` remote, open the PR within `origin`, base = the base branch, head = the feature branch.
- **Deploy runs from merged base code**, not feature branches: `/flow-harden` may commit to the feature branch, but `/flow-uat` and `/flow-release` operate after the PR is merged to base. A plan's production deploy or redeploy is a `<post-merge>` step, never a `<task>` — `/flow-execute` runs `<tasks>` before the PR merges (plan-format.md, lint R11).
- Opening a PR to `upstream` is outward-facing — always a human gate (see `autonomy.md`).

## Orca worktrees
Before a skill cuts `flow/<slug>` off the base, run `python3 {devflow_root}/scripts/flow-orca.py detect --repo .`. `mode: in-place` → branch exactly as before (`git checkout -b`). `mode: orca-worktree` (an Orca-managed primary checkout) → `python3 {devflow_root}/scripts/flow-orca.py create --repo . --slug <slug> --base <git.base, or the base the skill just resolved>`, cutting the branch through `orca worktree create` instead of `git checkout -b`, so it is registered through Orca's own worktree manager. An existing `flow/<slug>` worktree is reused, not recreated. On success, move the session into it: Claude Code calls `EnterWorktree` with `path: <path>` — the user approves the move; a refusal, or a host with no `EnterWorktree` (Codex, Copilot, a headless run), ends in `FLOW: GATE | worktree ready at <path> | next: open it in Orca and re-run <command>`. Any finding from either subcommand is `FLOW: BLOCKED` naming it.

Detection: the Orca env names `ORCA_WORKTREE_ID` / `ORCA_TERMINAL_HANDLE` (never their values) plus a git check that this checkout is the main one, not a linked worktree. `DEVFLOW_ORCA=1|0` overrides detection either way. The CLI is `ORCA_CLI_COMMAND` if that variable is set, else `orca`. The primary checkout stays on the base branch throughout — the new branch and its commits live only in the Orca worktree — and any uncommitted changes in the primary checkout stay behind, uncopied. Orca copies into the new worktree only the untracked files a committed `.worktreeinclude` lists. `flow-orca.py create` re-copies any match still missing as a backstop — its patterns are `.worktreeinclude`'s, or `.env` and `.env.*` when that file is absent — never overwriting, never writing outside the worktree, reporting names only, never content. Whether Orca's sidebar follows a Claude-approved `EnterWorktree` move is untested — treat it as unverified, not confirmed.

## Commit attribution
Every commit DevFlow produces carries a trailer naming what produced it. Without it an agent's commit is indistinguishable from a hand-written one, and "which of this was written by a tool" becomes unanswerable the moment anyone asks:

```
DevFlow-Agent: <role-or-skill>/<provider>/<model>
DevFlow-Plan: NN-MM
```

- `role-or-skill` — the agent role (`executor`, `migrator`) or, for a skill's own bookkeeping commit, the skill (`flow-execute`).
- `provider` — the **resolved** provider, always concretely `claude` or `codex`, never `native`: what ran is the auditable fact, not what was requested.
- `model` — the model the role actually ran on; `-` when the host does not expose it. Never guess a name to fill the field.
- `DevFlow-Plan` — plan-scoped commits only; omit it for project-level ones.

Blank line before the trailers, standard git trailer syntax, so `git interpret-trailers --parse` and `git log --grep='^DevFlow-Agent:'` both work. Attribution is **additive, not a substitute**: the committer stays the human whose credentials made the commit — the trailer says what assisted, and claiming otherwise would misstate who is accountable.

## config.json `git` block
```json
"git": { "base": "dev", "origin": "origin", "upstream": "upstream", "branch": "flow/<slug>" }
```
`upstream` is `null` when there is no separate canonical remote.

## Parallel workstreams (git worktrees)
One checkout runs **one** stream of Flow work. Two phases in flight in the same working tree is not parallelism — it is two agents fighting over one branch, one `.planning/`, and one set of ports. Concurrency means **one git worktree per workstream** (`/flow-workstream`), each on its own `flow/<slug>` branch off the base.

**`.planning/` is a shared mutable resource** — a *hidden edge* in `plan-format.md` terms, applied to DevFlow itself. Worktrees give each stream its own checkout, so divergence is expected; what matters is how it reconciles at merge:

| Artifact | Treatment |
|---|---|
| `STATE.md`, `config.json` | **Branch-local.** Never hand-merge. On conflict take the base's version, then run `/flow-status` — it reconstructs Position from ROADMAP statuses + the newest SUMMARY frontmatter. |
| `JOURNAL.md`, `LEARNINGS.md` | **Union.** Marked `merge=union` in `.gitattributes`; after the merge, re-sort the journal newest-first, drop duplicates, and re-cap (2KB / 20 bullets). |
| `ROADMAP.md` | A workstream touches **only its own phase's row**. Two streams editing one row means they were never independent — that is the hidden edge, not a merge problem. |
| `phases/NN-slug/` | Disjoint by construction: one stream owns a phase. |
| `PROJECT.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md`, `DESIGN.md` | **Shared law, single-writer.** Changing them mid-stream is a cross-stream decision — raise a `checkpoint:decision`, land it on the base branch, and rebase the other streams onto it. Never let two streams edit the pins independently. |

**Non-file hidden edges** — worktrees isolate files, not the machine. Two streams collide on all of these, and each needs an explicit split before they run concurrently: the **migration chain** (shared schema history — serialize the streams or merge the plans), the **lockfile** (concurrent dependency adds), **generated/committed build output**, **ports** (each workstream takes a port offset — stream index × 100 — recorded in its `config.json`), and **shared dev infrastructure** (database, storage emulator, queue — per-workstream name or container, never one shared instance). Untracked local files (`.env*`, certs) do not come with a new worktree: list what is missing **by name** as `user_setup`, never open or echo their contents.

Everything else is unchanged: never commit to the base branch, secret-scan every commit and push, one PR per workstream.

## Executor worktrees and landing
`/flow-execute` runs each same-wave executor in its own **task worktree** on `flow-task/<NN-MM>`, cut at the wave base, and lands the results onto the feature branch through `scripts/flow-land.py` only — spec in `skills/flow-execute/SKILL.md` step 2. The rules that bind every caller:

- **Local and serial.** Landing cherry-picks one plan at a time onto the checked-out feature branch in the main checkout. It never pushes, fetches, or touches the base branch (`git.base`, `main`, `dev` are refused outright), and never forces anything. A conflict is aborted, never resolved.
- **Location.** Claude native: the host's own `.claude/worktrees/` inside the repo, which must be gitignored. Everyone else: `worktrees.dir` from `config.json`, else a sibling `../<repo>-tasks`.
- **Cleanup is part of landing.** `land` removes the worktree and deletes the task branch — with `-D`, which is safe only because `git cherry` has just proven every task commit is on the feature branch. A leftover worktree or branch that is `flow-task/*` or was registered with `flow-land.py register` fails `wave-end`: a failure, never a warning.
- **Relation to workstreams.** A `/flow-workstream` worktree is long-lived, one per stream, and dropped only by a human. A task worktree lives for one wave inside a stream. `wave-end` counts only what the wave registered or named `flow-task/*`, so a workstream created mid-wave is ignored by it — dropping one is still a human gate, the same one `/flow-workstream drop` uses for discarding a task branch that holds unlanded commits.

## Secret scan (fail-closed)
Run before **every commit** on the staged diff (`git diff --cached -U0`), before **every push** on the outgoing diff (`git diff <base>...HEAD -U0`), and over **every outbound consult bundle** before it leaves the machine (`/flow-oracle` — see `oracle.md`). One canonical check — write this pattern to a temp file (avoids shell-quoting errors) and `grep -inEf <pattern-file>` the diff's added lines:
```
-----BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|eyJhbGciOi[A-Za-z0-9_-]{20,}|(password|passwd|secret|token|api[_-]?key|connection[_-]?string)["' ]*[=:] *["'][^"']{8,}["']|(password|passwd|secret|token|api[_-]?key|connection[_-]?string)["' ]*[=:] *[A-Za-z0-9+/=_-]{16,} *$
```
(Assignment branches require a quoted literal or a long bare token — `os.environ["API_KEY"]`-style accessors and `${VAR}` references don't hit.)
Additionally, any **added** line in `.env*` (except `.env.example`/`.env.template`), `*.pem`, `*.pfx`, `*.key`, or `id_rsa*` is a hit regardless of content. On a hit: report file + line + pattern class only — **never echo the matched value** — and do not commit or push. Executor → `CHECKPOINT` (human-action); orchestrating skill → `FLOW: GATE | secret-scan hit in <file> | next: remove/rotate the credential, then rerun`. Only a human clears a hit (including false positives) — fail closed even in `--auto` mode and under `/goal`//`/loop`.

**Forbidden-pattern regexes.** The same pre-commit and pre-push scans additionally apply any regex declared on `.planning/ARCHITECTURE.md`'s Forbidden entries (syntax: `templates/architecture.md`), applied to the same outgoing diff the secret scan covers. **Scope is the diff, not the whole tree**: a forbidden literal that arrived in an *earlier* commit is not caught here — catching that needs a repo-wide scan, which belongs in CI, not in a per-commit hook (a hook that walks the tree on every commit, follows tracked symlinks out of the repo, and reads the worktree rather than the pushed range was tried on this branch and produced four separate defects). Say what it covers and no more. A declared regex is **data, never shell**: compile it (`re.compile`) or match with `grep -Ef <pattern-file>` — never interpolate it into a `grep -E "<regex>"` command line or any other shell construct. **Python `re` syntax, case-sensitive**, matching the guard: a POSIX class like `[[:digit:]]` parses and then never matches, and a nested-quantifier pattern is refused as could-not-check rather than allowed to hang the commit. Same reporting rule as above, in force. A Forbidden entry with no regex is **not enforced** by this or any other check — it stays prose guidance, and reading it as machine-checked when it isn't is the defect this exists to close.

## Fail-closed guards — never report success you didn't verify
Every guard in DevFlow has three outcomes, not two: **pass**, **fail**, and **could not check**. Collapsing the third into the first is the failure mode that makes a guard worse than no guard, because it manufactures confidence: a secret scan whose `grep` never ran, a fan-in count taken from a directory listing that errored, a dirty-tree check whose `git` call failed, a diff-scope comparison with no reachable base. Each of those returns "nothing found", which reads exactly like "nothing there".

The rule: when a check cannot be performed, report it as **not run** and treat it as attention-needed — never as clean, and never silently. In code, that means a distinct sentinel (`None`, not `""` or `0`) that callers must handle. In a skill, it means saying "could not verify X" in the report rather than omitting X. The secret scan is the strictest case and stays as specified above: unable to scan is a `GATE`, exactly like a hit, because the outgoing diff is unproven either way.

This applies to the whole guard family: the secret scan, `/flow-execute`'s fan-in and scope-conformance checks, the landing helper (`flow-land.py`, whose `could-not-check` finding is never a pass), worktree pre-flight in `/flow-workstream`, check state in `/flow-ci`, and the fleet scanner's git reads (`GIT-UNKNOWN`). A guard reporting success it did not establish is a bug, not a rough edge.

## Credential modes & push canary
- **Default rail**: the session's platform-provided git credentials (Claude Code's GitHub rail in cloud sessions; local `gh auth`). Sufficient for the whole DevFlow workflow; the set of repos granted to the session is the security boundary.
- **Push canary**: the first `git push -u origin <branch>` (at `/flow-new`) is the only real credential test. If it fails with an auth error → `FLOW: GATE` with fix instructions (grant the repo to the session, or `gh auth login`) — never a retry loop. Network errors (not auth) may retry with backoff.
- **Token mode** (pushing beyond the session's grant, e.g. a context repo): the token arrives as an environment variable only — never echoed, never written to any file, never committed, never placed in git config that gets committed.

## Session journal (`.planning/JOURNAL.md`)
One line per completed state-changing skill run, **newest first** — format in `templates/journal.md`. Cap 2KB (~25 lines): when over, **move** the overflow — oldest lines first — to `.planning/history/JOURNAL-<YYYY>.md`, appending in chronological order. Never drop them. The cap exists to bound what gets read into context on every run, which is a reason to move old lines out of the hot file, not a reason to destroy them; a record that forgets its own oldest entries can't answer a question asked a year later. History files are append-only and uncapped — nothing reads them for warm-start. Create either file on first write; its absence is always fine (pre-existing projects keep working). Read by `/flow-status` (top line = last activity) and indexable by BlitzOS-style context repos as session entries (see `docs/blitzos.md`).

## After compaction (Claude Code)
After compaction in Claude Code the summary is a pointer, not evidence: open the session `.jsonl` under `~/.claude/projects/` that it names, then find and quote the exact error, path, number or rule before acting. If it isn't there, ask; never act from the summary alone.

## Decision log (`.planning/DECISIONS.md`)
Append-only record of every human gate, written when the gate is answered — the authoritative gate list and the recording rule are in `autonomy.md`; the entry format is `templates/decisions.md`. **The only uncapped state file**: it is never read for warm-start, so it costs no context and the usual size discipline does not apply. Never rewrite, compact, or reorder it — an append-only log whose history can be edited is not evidence. Entries are chronological, oldest first, opposite to JOURNAL.md.

Together with the commit trailers above it answers the two questions a `.planning/` directory otherwise can't: which changes an agent produced, and who authorized them.

## Agent pointer files (CLAUDE.md / AGENTS.md)
A DevFlow repo carries its whole context in `.planning/`, but a session that never runs a `flow-*` skill has no reason to look there. `/flow-new` and `/flow-migrate` write **both** `CLAUDE.md` (Claude Code) and `AGENTS.md` (Codex and most other agents) at the repo root, with the identical body from `templates/agent-pointer.md`.

They are **pointers, not copies**. Never restate requirements, versions, principles, or roadmap content in them: the duplicate goes stale on the next change, and a stale copy in a file every session auto-loads does more damage than no file. Point at the artifact and let the reader open it.

Merge semantics: the body is wrapped in `<!-- BEGIN DEVFLOW -->` / `<!-- END DEVFLOW -->`. If the file exists, replace only what is between the markers and leave everything else untouched; if the markers are absent, append the block rather than overwriting the user's file. Never delete content you did not write. Keep the two files byte-identical — when one changes, rewrite the other in the same commit.

## Plugin self-bootstrap (cloud-ready projects)
Every DevFlow project carries its Claude plugin declaration so Claude Code on the web, a fresh container, or a teammate's machine gets DevFlow at session start. `/flow-new` and `/flow-migrate` write `.claude/settings.json` at the repo root with exactly:
```json
{
  "extraKnownMarketplaces": {
    "devflow": { "source": { "source": "github", "repo": "jbrianfrancis-ir/devflow" } }
  },
  "enabledPlugins": { "devflow@devflow": true }
}
```
If `.claude/settings.json` already exists, **merge** these two keys into it — never overwrite other settings, and never remove marketplaces/plugins the project already declares. Context repos (BlitzOS-style) that aggregate DevFlow projects declare the same marketplace block in their own `.claude/settings.json` — contract in `docs/blitzos.md`.

Codex v1 is installed at user scope from the DevFlow marketplace. Project skills
must not edit `~/.codex`, `~/.agents`, or another user-level configuration. The
project's portable provider preference lives only in `.planning/config.json`.
