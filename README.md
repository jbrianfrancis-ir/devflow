# DevFlow

Token-efficient spec-driven development for Claude Code, local Codex clients and GitHub Copilot. Fresh-context subagents, wave-parallel execution, plan checking, independent diff review, goal-backward verification that abstains rather than guessing, and durable `.planning/` state. Claude invokes skills as `/flow-*`; Codex invokes the same skills as `$flow-*`.

## Install

### Claude Code

```
/plugin marketplace add jbrianfrancis-ir/devflow
/plugin install devflow@devflow
```

### Codex CLI, app, or IDE

```text
codex plugin marketplace add jbrianfrancis-ir/devflow
codex plugin add devflow@devflow
```
### GitHub Copilot (CLI and VS Code)

Copilot CLI (then `/skills list` in a session shows the `flow-*` skills):

```text
copilot plugin marketplace add jbrianfrancis-ir/devflow
copilot plugin install devflow@devflow
```

VS Code agent mode (agent plugins are in preview): set `chat.plugins.enabled` to `true`, then open
`vscode://chat-plugin/install?source=jbrianfrancis-ir%2Fdevflow&plugin=devflow`, or run
**Chat: Open Customizations** → **Browse** → **Configure Marketplaces** → **Add Marketplace**
`jbrianfrancis-ir/devflow`, and **Install** DevFlow. A plugin the CLI installed also appears in
VS Code. Walkthrough: [docs/getting-started-copilot.md](docs/getting-started-copilot.md).
## Quick start

1. `/flow-new` — run it in the repo you want to work in (new or existing). It asks a bounded round of
   questions, then writes `.planning/` (`REQUIREMENTS.md`, `ROADMAP.md`, `STATE.md`, `config.json`, …) on a
   new `flow/<slug>` feature branch.
2. `/flow-plan 1` — discusses the phase's open decisions, then writes and checks the phase's plans.
3. `/flow-execute 1` — runs the plans in dependency waves via executor subagents, then verifies the phase.
4. Repeat 2–3 for each phase. `/flow-status` at any point prints where you are and the exact next command.
5. `/flow-pr` once a phase is verified — pushes the branch and opens a pull request.

```
/flow-new ──► /flow-plan 1 ──► /flow-execute 1 ──► … all phases verified …
         ──► /flow-harden ──► /flow-pr ──► /flow-ci ──► (merge) ──► /flow-uat ──► human sign-off ──► /flow-release
```

What happens inside a phase — the wave graph, the smoke gate, state files: [docs/execution-model.md](docs/execution-model.md).

![Side-by-side chart comparing a traditional SDLC with a coding copilot against the DevFlow loop and where each keeps project context, plus the DevFlow artifact chain, human gates and guardrails, trade-offs, when to use each, and how a production incident opens the next cycle](docs/assets/sdlc-vs-devflow.png) ([editable SVG](docs/assets/sdlc-vs-devflow.svg))
### Running it hands-off

Steps 2–4 are the loop, and you don't have to type each one. Every skill ends in a
machine-checkable `FLOW:` line, so Claude Code's `/goal` can drive the loop and stop on its own:

```
/goal FLOW says DONE, GATE, or BLOCKED, or stop after 40 turns
/flow-next
```

`/flow-next` advances exactly one step — plan, execute, replan gaps, or harden — and reports
`CONTINUE`, `GATE`, `BLOCKED`, or `DONE`. The goal keeps re-invoking it while the answer is
`CONTINUE`, and stops when the roadmap is finished or a decision needs you. `/loop /flow-next` does
the same at a background cadence.

It stops for you rather than guessing: opening a pull request, clearing a secret-scan hit, accepting
a knowingly-shipped defect, and every other human gate never auto-proceed. Set the turn cap to
something you're willing to spend. Full recipes, the loop rails that stop a run going nowhere, and
the complete gate list: [docs/autonomy.md](docs/autonomy.md).

## Commands

| Loop | Command | Does |
|------|---------|------|
| core | `/flow-new` | Initialize project (greenfield or existing repo) → requirements, roadmap, state |
| core | `/flow-migrate` | Convert a GSD project to DevFlow — history archived, context distilled, position preserved |
| core | `/flow-plan N` | Discuss decisions, optional research, write + check plans (`--auto`, `--gaps`, `--research`, `--panel`) |
| core | `/flow-execute N` | Run plans in parallel waves via executor subagents, then verify |
| core | `/flow-verify N` | Re-verify a phase; walk through batched human checks |
| auto | `/flow-next` | Advance exactly one step — the driver for `/goal` and `/loop` |
| ad-hoc | `/flow-quick <task>` | Small task with Flow guarantees, no ceremony |
| ad-hoc | `/flow-debug <symptom>` | Hypothesis-driven debugging with session-resumable state; `--incident <alert or link>` opens a session from a production alert, traced to the release deployed then (SHA, UAT sign-off, PRs) |
| ad-hoc | `/flow-oracle <question>` | Second opinion from an external model — curated context bundle, `--panel` cross-check, resumable consults |
| ad-hoc | `/flow-status` | Position + next command (`--all` for the fleet board, `--pause` to stop cleanly, `--reset-run` to re-arm the loop rails) |
| ad-hoc | `/flow-audit` | Read-only cross-artifact consistency check — coverage both ways, drift, open clarifications, principle conflicts, CI-parity (`--docs` checks README/docs claims against the tree; `--drift` checks plan, STATE and decisions against the code and git history, plus CI-parity and a model-era instruction pass; `--safety` checks test-DB, recursive-delete, CI-agent and hazard-warning guards) |
| parallel | `/flow-workstream` | Run phases side by side — one git worktree per stream (`new`, `list`, `drop`). In an Orca primary checkout, `/flow-new`, `/flow-execute`, `/flow-harden` and `/flow-quick` cut their branch as an Orca worktree ([details](docs/parallel-work.md#orca)) |
| ad-hoc | `/flow-todo <idea>` | Capture without derailing; `--incident <alert or link>` captures a production alert for later, with the same release trace |
| ad-hoc | `/flow-undo <sha>` | Explicit-only undo of unpublished commits on a feature branch — preview, human confirmation, apply with a backup ref; refuses published work, merges, and the base branch |
| memory | `/flow-map` | Codebase memory for planners/executors (`--docs`, `--refresh`) |
| design | `/flow-design` | Per-app design brief + tokens on the org brand base, or link + pull a Claude Design (claude.ai/design) system (`--refresh`); required before UI builds |
| guardrails | `/flow-hooks` | Scaffold deterministic base-branch, protected-paths, secret-scan, dependency, and destructive-git hooks into `.claude/settings.json` |
| integrate | `/flow-pr` | Independent lens review of the outgoing diff, push to origin, open a PR (narrative recap + reviewer's guide) against upstream (`--adversarial` reviews through the peer provider and adjudicates into a ledger) |
| integrate | `/flow-ci` | Drive the open PR to green — watch checks, fix failures, answer bot review threads |
| triage | `/flow-triage` | Pre-screen incoming third-party PRs against ARCHITECTURE.md/REQUIREMENTS.md, flag only the promising ones for human review (`--all`, `--export`) |
| deploy | `/flow-harden` | Production audit vs Aspire checklist; fix findings |
| deploy | `/telemetry-readiness` | Read-only telemetry gate — every deployed service emits traces, metrics and logs to a workspace-based Application Insights that exists and is wired to it; `PASS`/`FAIL`/`UNVERIFIED` per check, `--scope` code / platform / all ([docs](docs/telemetry-readiness.md)) |
| deploy (opt-in) | `/flow-prod-readiness` | Read-only platform readiness review — once per app before go-live and after major infra changes, never per PR; edge geo-filter, WAF + false-positive check, identity on every request, private DB, secrets, audit log, tested restore, capacity/shutdown, monitoring; `pass`/`gap`/`unknown` + owner ([docs](docs/prod-readiness.md)) |
| deploy (opt-in) | `/flow-security-audit` | Optional pre-production security audit — off by default, never run by `/flow-next`; guidance vs full audit, hunter≠verifier, `confirmed`/`needs_validation`/`rejected` ([docs](docs/security-audit.md)) |
| deploy | `/flow-uat` | Deploy to UAT (provision on first deploy), generate acceptance test plan |
| deploy | `/flow-release` | Production deploy, gated on per-SHA UAT sign-off |

Retired in 0.49.0: `/flow-second-opinion` (its trial ended 2026-10-30) — use `/flow-pr --adversarial` for a peer-provider review or `/flow-oracle` for an outside model. `/flow-test-policy` — the [test policy](plugins/devflow/references/test-policy.md) still applies on its own through plan, execute, verify and the review tests lens. Details: [CHANGELOG](CHANGELOG.md).

## Configuration

- `--provider native|claude|codex` on the delegating skills, and the project default `agents.provider` in
  `.planning/config.json` (`"agents": {"provider": "native"}`) — the flag wins over the file.
- Other keys `.planning/config.json` carries, named not explained: `commit_docs`,
  `agents.models.<role>`, `agents.effort.<role>`, `autonomy.max_iterations`, `autonomy.max_repeats`,
  `autonomy.max_hours`, `git.base`, `git.origin`, `git.upstream`, `git.branch`, `deploy.tool`, `usage_report`.
- Provider dispatch, model tiers and per-role effort: [docs/providers.md](docs/providers.md). Loop rails: [docs/autonomy.md](docs/autonomy.md).

## Doorbell (optional)

`/flow-pr` can send a `pr_ready` webhook event when it opens a pull request, and `/flow-ci`
can send `ci_green` when the PR's checks go green on its head SHA, so an Engineering agent
wakes on the result instead of polling. It is an explicit step in each skill, not a hook. It
only sends for repos owned by `InformativeResearch` or `jbrianfrancis-ir` whose name starts
with `SpecialProjects.` or `AutomationHub.`; anything else is logged as rejected.

Setup: copy the webhook URL and the sender key from the Grok Bot routine panel for the routine
named "Claude Code doorbell (ci_green)", then (the key never goes on a command line or into
shell history):
```
mkdir -m 700 ~/.config/grok-doorbell
(umask 077; printf 'webhook URL: '; read -rs v && echo && printf '%s\n' "$v" > ~/.config/grok-doorbell/url)
(umask 077; printf 'sender key: '; read -rs v && echo && printf '%s\n' "$v" > ~/.config/grok-doorbell/sender-key)
```
The directory must stay mode 700 and `sender-key` mode 600 (`url` must not be group- or other-writable), or
nothing is sent and one warning goes to stderr. The payload carries only `v`, `kind`, `repo`,
`pr`, `pr_url`, `head_sha`, `idem`, `hop` and `sent_at`: no logs, diffs, prompts or secrets.
`ci_green` is capped at 10 per ET day and 3 per pull request; overflow is logged, not sent,
and `pr_ready` is never capped. Every call, configured or not, appends one line to
`~/.local/state/grok-doorbell/doorbell.jsonl` and prints one stdout line; with no config it
makes no network call and writes no stderr. `pr_ready` is sent but the receiver only logs it;
only `ci_green` wakes anyone. Details: the `plugins/devflow/scripts/flow-doorbell.py` docstring.

## Documentation

Every topic page this README links out to — providers, execution model, autonomy, parallel work,
provenance, and more — is indexed at [docs/README.md](docs/README.md).

## License and acknowledgements

Concept lineage and upstream credit: [docs/acknowledgements.md](docs/acknowledgements.md). Required attributions are in `NOTICE`.

MIT licensed — see `LICENSE`.
