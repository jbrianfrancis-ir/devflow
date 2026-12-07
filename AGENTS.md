<!-- BEGIN DEVFLOW -->
## This repo uses DevFlow

Read `.planning/STATE.md` first. It names the current phase, what is in flight, and the
next command to run. Everything DevFlow knows lives on disk under `.planning/` — not in
chat history — so a cold session loses nothing.

`.planning/ARCHITECTURE.md` is **law, not advice**: stay on the major versions it
records (exact versions live in the manifests and lockfiles, so a minor/patch bump needs
no doc edit), use nothing from its Forbidden list, and treat its `## Principles` as
binding. Work that needs something outside it, including a major-version change, is a
decision for the human, never an improvisation.

**Git**: never commit to the base branch. Work lands on a `flow/<slug>` feature branch
and integrates by pull request. Never run a production deploy or redeploy from an
unmerged commit — that step belongs after the PR merges, never in `/flow-execute`.
Never commit credential material or repeat a secret value in your replies, docs, commits
or PR bodies; refer to env vars by name. Reading or editing a local `.env*` file when the
work needs it is fine — the outgoing secret scan still runs.

**Evidence over assertion**: a claim that something works needs a command that ran, a
test that passed, or a code path traced. "Should work" is not a result. A repeated
mistake gets a deterministic lint/check whose error explains the fix, not a prose rule.
Where a doc's description of existing code is wrong, follow the code and list each mismatch
in your final reply; rules (directives, ARCHITECTURE.md, DESIGN.md) still bind.

`/flow-security-audit` is an opt-in pre-production gate — off by default, never run by
`/flow-next`; invoke it before `/flow-uat` or `/flow-release` only when a human asks.
<!-- END DEVFLOW -->

## Note for this repo specifically

This repository is the DevFlow plugin **source**. Its plugin declaration points at the
published marketplace build, so a fresh session gets working `flow-*` skills — but that
is the released plugin, not this working tree. When testing a change to skill or agent
content, load it from the repo-root marketplace manifest (`.claude-plugin/marketplace.json`
for Claude, `.agents/plugins/marketplace.json` for Codex) rather than assuming the
installed copy reflects your edits.

A PR that touches `plugins/devflow/**` includes the host smoke receipt from
`.github/pull_request_template.md`: from a throwaway fixture directory, load this working tree
for one session only with `claude --plugin-dir <checkout>/plugins/devflow`, run one skill (for
example `/devflow:flow-status`), and paste the key output line. A host not run is recorded
as `NOT RUN — <reason>`. Details: `docs/installation.md`.
