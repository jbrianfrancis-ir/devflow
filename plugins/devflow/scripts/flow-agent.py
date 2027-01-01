#!/usr/bin/env python3
"""Run one bounded DevFlow role through an authenticated Claude or Codex CLI."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

READ_ONLY_ROLES = {"adjudicator", "mapper", "researcher", "plan-checker", "plan-reviewer",
                   "reviewer", "triager", "verifier"}
WRITE_ROLES = {"planner", "executor", "migrator", "consultant", "prober"}
# Write roles whose writes belong OUTSIDE the repo. A prober builds a throwaway project to
# test one assumption; it needs workspace-write to build at all, but the repo is not what it
# may write to. Rooting its sandbox at a scratch dir makes "never touches the repo" a real
# sandbox property for the codex peer (`--sandbox`/`--cd` below, OS-enforced). The claude CLI
# has no directory-scoping flag for arbitrary tool use — `--add-dir` only ADDS allowed
# directories and does not confine the Bash tool at all, which a prober needs to build
# anything (checked: `claude --help`, no `--sandbox`/equivalent exists) — so on that peer the
# boundary is only the process cwd plus the prompt contract, same as the natively-spawned
# case. Keep hosts.md/flow-prober.md's wording matched to this per provider; a guarantee
# stated more strongly than the code delivers is the defect this guard family exists to
# close. Must be a subset of WRITE_ROLES (validate-plugin.py checks): a read-only sandbox
# cannot build anything.
SCRATCH_ROLES = {"prober"}
ALL_ROLES = READ_ONLY_ROLES | WRITE_ROLES
# Effort levels each peer CLI accepts, checked before any dispatch. claude: `claude --help`
# on 2.1.283 lists `--effort <level>` as low, medium, high, xhigh, max. codex is absent on
# purpose: its config schema types reasoning effort as whatever value the model advertises,
# with no fixed set this bridge could check, so an effort for codex is refused rather than
# guessed. Absent or "inherit" means CLAUDE_DEFAULT_EFFORT for the claude peer and no flag
# at all for codex.
EFFORT_LEVELS = {"claude": {"low", "medium", "high", "xhigh", "max"}}
# What a headless claude peer launches with when the caller names nothing. `opus` is the
# CLI's alias for the latest Opus; `default` is never passed, because it means whatever the
# signed-in account happens to default to.
CLAUDE_DEFAULT_MODEL = "opus"
CLAUDE_DEFAULT_EFFORT = "high"
CLAUDE_ENV = {"CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "20"}
# Stops that need a person, matched on the CLI's own wording (strings read from the Claude
# Code 2.1.358 binary). Checked only when the peer gave no usable result: a finished role
# may write about trust dialogs, and the CLI also prints the trust line as a mere warning.
CLAUDE_STOPS = (
    ("folder trust", re.compile(r"has not been trusted|folder is not trusted|"
                                r"trust (?:dialog|prompt)|trust this (?:folder|workspace)",
                                re.IGNORECASE)),
    ("account switch", re.compile(r"allow-account-switch|account[ _-]switch|"
                                  r"continue on (?:the|your) current sign-in|"
                                  r"belongs to another account", re.IGNORECASE)),
)
# GitHub owners whose repos we wrote. A claude peer started in any other checkout (a
# third-party clone) runs with `--setting-sources user`, so the repo's own
# .claude/settings.json and settings.local.json (hooks, permissions, plugins) never load
# headless. Checked live on Claude Code 2.1.312: that flag also drops the project
# CLAUDE.md and .claude/skills, which is the point for a repo we did not write. Trust comes
# from the origin/upstream remotes only, never from a file in the repo, so a clone cannot
# vouch for itself.
TRUSTED_REMOTE_OWNERS = {"informativeresearch", "jbrianfrancis-ir"}
FIELDS = {"status", "summary", "artifacts", "completed", "checkpoint", "error"}
RESULT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "status": {"type": "string", "enum": ["COMPLETED", "CHECKPOINT", "FAILED"]},
        "summary": {"type": "string"},
        "artifacts": {"type": "array", "items": {"type": "string"}},
        "completed": {"type": "array", "items": {"type": "string"}},
        "checkpoint": {"type": ["string", "null"]},
        "error": {"type": ["string", "null"]},
    },
    "required": sorted(FIELDS),
}
# Opt-in observed usage (`"usage_report": true` in .planning/config.json). Off — the key
# absent or false — the emitted JSON is byte-for-byte what it was before this existed. On,
# it gains one `usage` object of numbers and enum strings only: never prompt, output, error
# or stderr text. Tokens come from the claude peer's `modelUsage`, summed over every model:
# checked on Claude Code 2.1.319, its top-level `usage` covers only the final message (10
# in / 149 out on a run whose `modelUsage` showed ~117k, a nested agent included). The
# codex peer runs without `--json`, so it reports no tokens: `unknown`, never 0. Record
# and report semantics live in flow-usage.py.
MODEL_USAGE_KEYS = ("inputTokens", "outputTokens", "cacheReadInputTokens",
                    "cacheCreationInputTokens")


def failure(message: str) -> dict:
    return {"status": "FAILED", "summary": "", "artifacts": [], "completed": [],
            "checkpoint": None, "error": message}


def resolve_provider(requested: str | None, configured: str | None, host: str) -> str:
    """Apply command > project > native precedence and resolve native to host."""
    selected = requested or configured or "native"
    if selected not in {"native", "claude", "codex"}:
        raise ValueError(f"unsupported provider: {selected}")
    if host not in {"claude", "codex"}:
        raise ValueError(f"unsupported host: {host}")
    return host if selected == "native" else selected


def configured_provider(repo: Path) -> str | None:
    """Read `agents.provider` from the project config; absent or unreadable is None."""
    try:
        config = json.loads((repo / ".planning" / "config.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    agents = config.get("agents") if isinstance(config, dict) else None
    provider = agents.get("provider") if isinstance(agents, dict) else None
    return provider if isinstance(provider, str) else None


def configured_effort(repo: Path, role: str) -> object:
    """Read `agents.effort.<role>` from the project config; absent or unreadable is None."""
    try:
        config = json.loads((repo / ".planning" / "config.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    agents = config.get("agents") if isinstance(config, dict) else None
    effort = agents.get("effort") if isinstance(agents, dict) else None
    return effort.get(role) if isinstance(effort, dict) else None


def configured_usage_report(repo: Path) -> bool:
    """`usage_report` from the project config: on only when literally true.

    Absent, false, or an unreadable config is off; any other value is an error, so a typo
    such as "yes" fails loudly instead of quietly reporting nothing."""
    try:
        config = json.loads((repo / ".planning" / "config.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(config, dict) or "usage_report" not in config:
        return False
    value = config["usage_report"]
    if not isinstance(value, bool):
        raise ValueError(f"usage_report must be true or false, got {value!r}")
    return value


def observed_tokens(provider: str, stdout: str) -> int | str:
    """Cumulative tokens the claude peer reported in `modelUsage`; `unknown` otherwise."""
    if provider != "claude":
        return "unknown"
    try:
        outer = json.loads(stdout)
    except json.JSONDecodeError:
        return "unknown"
    models = outer.get("modelUsage") if isinstance(outer, dict) else None
    if not isinstance(models, dict) or not models:
        return "unknown"
    total = 0
    for entry in models.values():
        if not isinstance(entry, dict):
            return "unknown"
        for key in MODEL_USAGE_KEYS:
            value = entry.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                return "unknown"
            total += value
    return total


def usage_record(provider: str, model: str | None, stdout: str, seconds: float,
                 status: str) -> dict:
    """What this dispatch was observed to use. `model` is the one requested, if any;
    `outcome` is the status this bridge emitted for it (a timeout emits FAILED)."""
    return {"source": f"{provider}-cli", "provider": provider, "model": model or "unknown",
            "tokens": observed_tokens(provider, stdout),
            "duration_ms": int(round(seconds * 1000)), "outcome": status.lower()}


def resolve_effort(requested: str | None, configured: object, provider: str) -> str | None:
    """Apply command > project > provider default; an unsupported value is an error."""
    selected = requested if requested is not None else configured
    if selected is None or selected == "inherit":
        return CLAUDE_DEFAULT_EFFORT if provider == "claude" else None
    if provider == "codex":
        raise ValueError("effort for codex: unverified, not supported yet")
    if not isinstance(selected, str) or selected not in EFFORT_LEVELS.get(provider, set()):
        raise ValueError(f"unsupported effort for {provider}: {selected!r}")
    return selected


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=("claude", "codex"), required=True,
                        help="the CLI this bridge is being called from")
    parser.add_argument("--provider", choices=("native", "claude", "codex"),
                        help="omit to fall back to project config, then native")
    parser.add_argument("--role", choices=sorted(ALL_ROLES), required=True)
    parser.add_argument("--model", help="model for the peer CLI; names are "
                                        "provider-specific, so pass one valid for --provider; "
                                        "omitted, the claude peer gets opus")
    parser.add_argument("--effort", help="effort level for the peer CLI; omit to fall back "
                                         "to agents.effort.<role>, then high for the claude peer")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--prompt-file", required=True)
    parser.add_argument("--timeout", type=int, default=1800)
    return parser.parse_args()


def validate_result(value: object) -> dict | None:
    if not isinstance(value, dict) or set(value) != FIELDS:
        return None
    if value["status"] not in {"COMPLETED", "CHECKPOINT", "FAILED"}:
        return None
    if not isinstance(value["summary"], str):
        return None
    for key in ("artifacts", "completed"):
        if not isinstance(value[key], list) or not all(isinstance(x, str) for x in value[key]):
            return None
    for key in ("checkpoint", "error"):
        if value[key] is not None and not isinstance(value[key], str):
            return None
    return value


def remote_owner(url: str) -> str | None:
    """Owner segment of a GitHub remote URL (https, ssh or scp form), lowercased."""
    match = re.search(r"github\.com[:/]+([^/]+)/", url.strip(), re.IGNORECASE)
    return match.group(1).lower() if match else None


def trusted_repo(repo: Path) -> bool:
    """True when origin or upstream points at a GitHub owner we wrote; no remote is untrusted."""
    for remote in ("origin", "upstream"):
        try:
            run = subprocess.run(["git", "-C", str(repo), "remote", "get-url", remote],
                                 text=True, capture_output=True, stdin=subprocess.DEVNULL,
                                 timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            return False
        if run.returncode == 0 and remote_owner(run.stdout) in TRUSTED_REMOTE_OWNERS:
            return True
    return False


def build_command(provider: str, role: str, repo: Path, prompt: str,
                  schema_path: Path, model: str | None = None,
                  workdir: Path | None = None, effort: str | None = None) -> list[str]:
    access = "read-only" if role in READ_ONLY_ROLES else "workspace-write"
    # A scratch role's `root` becomes cwd for both peers. The codex branch below additionally
    # sandboxes writes to it with `--sandbox`/`--cd` — real, OS-enforced isolation. The claude
    # branch has no equivalent flag (see SCRATCH_ROLES above), so there `root` is only the
    # process cwd plus the prompt's boundary text; nothing stops an absolute-path write.
    root = workdir if workdir is not None else repo
    if workdir is not None:
        boundary = (f"You are the DevFlow {role} peer. Work only in {root} — a scratch "
                    "directory deleted when you exit. The repository is off-limits: never "
                    "create, modify or delete anything inside it, and never commit. ")
    else:
        boundary = f"You are the DevFlow {role} peer. Work only in {root}. "
    instruction = (boundary
                   + f"Access class: {access}. Do not start another provider CLI. "
                   "Never bypass permissions. Return only the requested structured result.\n\n"
                   + prompt)
    # Model names are provider-specific, so the caller passes one it knows is
    # valid for `provider`; absent, main() names one for claude and codex picks its own.
    if provider == "codex":
        return (["codex", "exec", "--cd", str(root), "--sandbox", access,
                 "--output-schema", str(schema_path), "--color", "never"]
                + (["--model", model] if model else []) + [instruction])
    permission = "plan" if access == "read-only" else "acceptEdits"
    # Repo-planted hooks must not fire in a clone we did not write (TRUSTED_REMOTE_OWNERS).
    sources = [] if trusted_repo(repo) else ["--setting-sources", "user"]
    return (["claude", "-p", "--permission-mode", permission, "--output-format", "json",
             "--json-schema", json.dumps(RESULT_SCHEMA)] + sources
            + (["--model", model] if model else [])
            + (["--effort", effort] if effort else []) + [instruction])


def main_checkout(folder: Path) -> Path | None:
    """Main checkout of the linked git worktree rooted at `folder`; None if it is not one.

    The main checkout's own worktree entry must name `folder`, so a folder cannot borrow
    another repo's trust with a hand-written .git file. Only a main checkout with an
    ordinary .git directory is recognised; a submodule's or --separate-git-dir's is not."""
    try:
        run = subprocess.run(["git", "-C", str(folder), "rev-parse", "--path-format=absolute",
                              "--git-dir", "--git-common-dir"], text=True, capture_output=True,
                             stdin=subprocess.DEVNULL, timeout=10, check=True)
        git_dir, common = (Path(line).resolve() for line in run.stdout.splitlines())
        listed = (git_dir / (git_dir / "gitdir").read_text(encoding="utf-8").strip()).resolve()
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if (common.name != ".git" or git_dir.parent != common / "worktrees"
            or listed != folder / ".git"):
        return None
    return common.parent


def untrusted_folder(cwd: Path) -> bool:
    """True when ~/.claude.json is readable and trusts neither `cwd` nor any parent, nor,
    for a linked git worktree, its main checkout by the same rule.

    A headless peer has nobody to answer the trust dialog. A missing or unreadable file is
    not evidence either way, so it does not block; claude_stop() still reads the outcome."""
    try:
        config = json.loads((Path.home() / ".claude.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    projects = config.get("projects", {}) if isinstance(config, dict) else None
    if not isinstance(projects, dict):
        return False

    def trusted(folder: Path) -> bool:
        entries = (projects.get(str(path)) for path in (folder, *folder.parents))
        return any(isinstance(entry, dict) and entry.get("hasTrustDialogAccepted") is True
                   for entry in entries)

    if trusted(cwd):
        return False
    main_repo = main_checkout(cwd)
    return main_repo is None or not trusted(main_repo)


def claude_outer(stdout: str) -> dict:
    """The claude peer's single JSON result document; {} when it is not one."""
    try:
        outer = json.loads(stdout)
    except json.JSONDecodeError:
        return {}
    return outer if isinstance(outer, dict) else {}


def claude_stop(stdout: str, stderr: str, finished: bool) -> str | None:
    """Name the unattended stop the claude peer hit, never quoting its text; None if none.

    `finished` is a zero exit with a valid structured result; only is_error overrides it."""
    outer = claude_outer(stdout)
    is_error = outer.get("is_error") is True
    if finished and not is_error:
        return None
    # In a result envelope the CLI's own message sits in these fields, never in
    # structured_output. `result` can also be the role's last words, so without is_error
    # main() calls a match only a possible stop.
    said = json.dumps([outer.get("result"), outer.get("errors")]) if outer else stdout
    stops = [name for name, pattern in CLAUDE_STOPS
             if pattern.search(said) or pattern.search(stderr)]
    return ", ".join(stops + ["is_error"] * is_error) or None


def extract_result(provider: str, stdout: str) -> dict | None:
    try:
        outer = json.loads(stdout)
    except json.JSONDecodeError:
        return None
    candidate = outer.get("structured_output") if provider == "claude" and isinstance(outer, dict) else outer
    return validate_result(candidate)


def emit(value: dict, code: int) -> int:
    print(json.dumps(value, separators=(",", ":")))
    return code


def finish(value: dict, code: int, usage_on: bool, provider: str, model: str | None,
           stdout: str, seconds: float) -> int:
    """Emit the result of a dispatch whose peer process ran; with usage on, attach its usage."""
    if usage_on:
        value = {**value, "usage": usage_record(provider, model, stdout, seconds,
                                                value["status"])}
    return emit(value, code)


def main() -> int:
    args = parse_args()
    repo = Path(args.repo).resolve()
    prompt_path = Path(args.prompt_file).resolve()
    if not repo.is_dir() or not (repo / ".git").exists():
        return emit(failure("repository is missing or is not a git checkout"), 2)
    if not prompt_path.is_file():
        return emit(failure("prompt file is missing"), 2)
    try:
        provider = resolve_provider(args.provider, configured_provider(repo), args.host)
    except ValueError as exc:
        return emit(failure(str(exc)), 2)
    if provider == args.host:
        # hosts.md: native means the current host and must never start a second CLI.
        return emit(failure(f"native provider resolved to the {args.host} host; "
                            "spawn an in-host agent instead of the bridge"), 2)
    try:
        effort = resolve_effort(args.effort, configured_effort(repo, args.role), provider)
    except ValueError as exc:
        return emit(failure(str(exc)), 2)
    try:
        usage_on = configured_usage_report(repo)
    except ValueError as exc:
        return emit(failure(str(exc)), 2)
    if shutil.which(provider) is None:
        return emit(failure(f"{provider} CLI is not installed or not on PATH"), 2)
    model = args.model
    child_env = os.environ.copy()
    if provider == "claude":
        if not model or model == "default":
            model = CLAUDE_DEFAULT_MODEL
        child_env.update(CLAUDE_ENV)

    with tempfile.TemporaryDirectory(prefix="devflow-agent-") as temporary:
        schema_path = Path(temporary) / "result.schema.json"
        schema_path.write_text(json.dumps(RESULT_SCHEMA), encoding="utf-8")
        # Scratch roles run rooted outside the repo; the dir dies with `temporary`.
        scratch = None
        if args.role in SCRATCH_ROLES:
            scratch = Path(temporary) / "scratch"
            scratch.mkdir()
        cwd = scratch or repo
        # The scratch dir is exempt: this process just created it, empty, so there is nothing
        # in it to trust. No other temp folder is.
        if provider == "claude" and scratch is None and untrusted_folder(cwd.resolve()):
            return emit(failure(f"claude peer not started: folder {cwd} is not trusted in "
                                "~/.claude.json; run claude once in it or a parent folder "
                                "and accept the trust dialog"), 2)
        command = build_command(provider, args.role, repo,
                                prompt_path.read_text(encoding="utf-8"), schema_path,
                                model, scratch, effort)
        started = time.monotonic()
        try:
            # stdin must be closed: codex exec reads a non-TTY stdin and would
            # otherwise block on an inherited pipe until --timeout expires.
            run = subprocess.run(command, cwd=cwd, text=True, capture_output=True,
                                 stdin=subprocess.DEVNULL, timeout=args.timeout,
                                 env=child_env)
        except subprocess.TimeoutExpired:
            return finish(failure(f"{provider} peer timed out"), 124, usage_on, provider,
                          args.model, "", time.monotonic() - started)
        except OSError as exc:
            return emit(failure(f"could not start {provider} peer: {exc.strerror}"), 2)
        elapsed = time.monotonic() - started

    result = extract_result(provider, run.stdout)
    stop = None
    if provider == "claude":
        models = claude_outer(run.stdout).get("modelUsage")
        used = ", ".join(models) if isinstance(models, dict) and models else "unknown"
        print(f"flow-agent: claude model used: {used}; effort: {effort}", file=sys.stderr)
        stop = claude_stop(run.stdout, run.stderr,
                           run.returncode == 0 and result is not None)
    if run.returncode != 0:
        # Provider stderr can contain repository context; expose only the status.
        return finish(failure(f"{provider} peer exited with status {run.returncode}"
                              + (f" ({stop} stop)" if stop else "")), 2,
                      usage_on, provider, args.model, run.stdout, elapsed)
    if stop:
        return finish(failure(f"{provider} peer stopped: {stop}" if "is_error" in stop else
                              f"{provider} peer returned malformed structured output "
                              f"(possible {stop} stop)"), 2,
                      usage_on, provider, args.model, run.stdout, elapsed)
    if result is None:
        return finish(failure(f"{provider} peer returned malformed structured output"), 2,
                      usage_on, provider, args.model, run.stdout, elapsed)
    return finish(result, 0 if result["status"] != "FAILED" else 2,
                  usage_on, provider, args.model, run.stdout, elapsed)


if __name__ == "__main__":
    sys.exit(main())
