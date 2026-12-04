#!/usr/bin/env python3
"""Detect an Orca-managed primary checkout and cut an Orca worktree for a new feature branch.

Outside Orca, DevFlow cuts `flow/<slug>` with `git checkout -b` directly in the checkout.
Inside an Orca primary checkout, cutting a branch there instead goes through Orca's own
worktree manager, so the new branch gets its own directory and Orca's sidebar can track it:

  detect --repo R           is this checkout Orca-managed and the primary (non-linked) one?
                             Emits {"orca":bool,"primary":bool,"source":"override|env|none",
                             "cli":path|null,"mode":"orca-worktree"|"in-place","findings":[]}.
                             `DEVFLOW_ORCA=1|0` overrides detection; any other value is a
                             `bad-override` finding. Unset, detection is the Orca env names
                             (`ORCA_WORKTREE_ID`, `ORCA_TERMINAL_HANDLE`) only — never their
                             values. `mode` is `orca-worktree` only when both orca and primary
                             are true; orca+primary with no CLI on PATH is a `no-orca-cli`
                             finding, not a silent fall-through to in-place.
  create --repo R --slug S --base B
                             Runs `<cli> worktree create --name S --branch flow/S
                             --base-branch B --json` from the repo root, parses the reported
                             path defensively (several possible JSON shapes), translates a
                             Windows UNC WSL path to its Linux form, and accepts it only when
                             `git worktree list` agrees the path holds `flow/S` — falling back
                             to what git lists on that branch otherwise. An existing
                             `flow/S` worktree is reused without calling Orca. Then copies any
                             untracked file matching `.worktreeinclude` (default `.env`,
                             `.env.*`) into the new or reused worktree as a backstop to Orca's
                             own copy, without overwriting or leaving the worktree through a
                             symlinked parent, reporting names only — file contents are
                             never read into this process's output.

Output is one JSON object; exit 0 ok, 1 findings, 2 usage. Fail-closed: a git call that
fails is a `could-not-check` finding, never a pass (conventions.md -> Fail-closed guards).
Never reads or prints the contents of any file it copies, and never calls the real Orca CLI
for a branch that already exists (Orca silently suffixes a taken name).

Stdlib only (ARCHITECTURE.md: Python 3.12+, no dependencies).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,57}$")
UNC_RE = re.compile(r"^\\\\(wsl\.localhost|wsl\$)\\[^\\]+\\(.+)$")
DEFAULT_INCLUDE_PATTERNS = (".env", ".env.*")
PATH_KEYS = ("result.worktree.path", "result.worktree.git.path", "result.path",
             "worktree.path", "path", "worktreePath")
BRANCH_KEYS = ("result.worktree.branch", "result.worktree.git.branch", "result.branch",
               "worktree.branch", "branch", "worktreeBranch")


class CouldNotCheck(Exception):
    """A check that could not be performed. Reported as a finding, never as clean."""


def finding(kind, detail, paths=None):
    item = {"kind": kind, "detail": detail}
    if paths:
        item["paths"] = paths
    return item


def git(repo, *args, check=True):
    result = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if check and result.returncode != 0:
        raise CouldNotCheck(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result


def out(repo, *args):
    return git(repo, *args).stdout.strip()


def toplevel(repo):
    return os.path.realpath(out(repo, "rev-parse", "--show-toplevel"))


def rev(repo, name):
    """The commit `name` resolves to, or None when it does not exist. `--verify -q` exits 1
    for a missing ref; any other non-zero exit means git could not check (could-not-check,
    never "absent" — conventions.md -> Fail-closed guards)."""
    result = git(repo, "rev-parse", "--verify", "-q", f"{name}^{{commit}}", check=False)
    if result.returncode == 0:
        return result.stdout.strip()
    if result.returncode == 1:
        return None
    raise CouldNotCheck(f"git rev-parse --verify {name} failed: {result.stderr.strip()}")


def worktree_branches(repo):
    """Registered worktrees as {branch: realpath}. Detached/bare entries have no branch."""
    entries, current = {}, None
    for line in out(repo, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            current = os.path.realpath(line[len("worktree "):])
        elif current and line.startswith("branch "):
            entries[line[len("branch "):].removeprefix("refs/heads/")] = current
    return entries


def translate_unc(path):
    """A Windows UNC WSL path (`\\\\wsl.localhost\\<distro>\\...` or `\\\\wsl$\\<distro>\\...`)
    translated to its Linux form. Any other path is returned unchanged."""
    match = UNC_RE.match(path)
    if not match:
        return path
    return "/" + match.group(2).replace("\\", "/")


def first_present(payload, dotted_keys):
    """The first string value found by walking each dotted key path into `payload`."""
    for dotted in dotted_keys:
        node = payload
        for part in dotted.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                node = None
                break
        if isinstance(node, str):
            return node
    return None


def detect(repo):
    """Orca + primary-checkout detection. Never reads the value of an ORCA_* variable other
    than ORCA_CLI_COMMAND (ORCA_AGENT_HOOK_TOKEN is a secret; the rest are just names)."""
    override = os.environ.get("DEVFLOW_ORCA")
    findings = []
    env_orca = "ORCA_WORKTREE_ID" in os.environ or "ORCA_TERMINAL_HANDLE" in os.environ
    if override == "1":
        orca, source = True, "override"
    elif override == "0":
        orca, source = False, "override"
    elif override is not None:
        findings.append(finding("bad-override", f"DEVFLOW_ORCA={override!r} must be 1 or 0"))
        orca, source = env_orca, "override"
    else:
        orca, source = env_orca, ("env" if env_orca else "none")

    git_dir = os.path.realpath(out(repo, "rev-parse", "--absolute-git-dir"))
    common_dir = out(repo, "rev-parse", "--git-common-dir")
    if not os.path.isabs(common_dir):
        common_dir = os.path.join(toplevel(repo), common_dir)
    primary = git_dir == os.path.realpath(common_dir)

    cli_name = os.environ.get("ORCA_CLI_COMMAND") or "orca"
    cli = shutil.which(cli_name)
    mode = "orca-worktree" if (orca and primary) else "in-place"
    if orca and primary and cli is None:
        findings.append(finding("no-orca-cli", "no Orca CLI on PATH; put the Orca CLI on "
                                "PATH or set DEVFLOW_ORCA=0"))
    return {"orca": orca, "primary": primary, "source": source, "cli": cli, "mode": mode,
            "findings": findings}


def copy_worktreeinclude(root, worktree_path):
    """Copy untracked files matching `.worktreeinclude` (default `.env`, `.env.*`) from `root`
    into `worktree_path`, skipping any that already exist. Names only — never file content."""
    custom = os.path.join(root, ".worktreeinclude")
    args = ["ls-files", "-z", "--others", "--ignored"]
    if os.path.isfile(custom):
        args.append(f"--exclude-from={custom}")
    else:
        for pattern in DEFAULT_INCLUDE_PATTERNS:
            args += ["-x", pattern]
    listed = git(root, *args).stdout.split("\0")
    real_wt = os.path.realpath(worktree_path)
    copied, kept = [], []
    for rel in filter(None, listed):
        src, dst = os.path.join(root, rel), os.path.join(worktree_path, rel)
        # A symlinked parent in the new worktree (committed on the base branch) would carry a
        # local secret outside it. Every destination's real parent stays under the worktree.
        if os.path.commonpath([os.path.realpath(os.path.dirname(dst)), real_wt]) != real_wt:
            raise CouldNotCheck(f"copying {rel!r} would leave the new worktree through a "
                                "symlinked parent directory; refused")
        if os.path.lexists(dst):
            kept.append(rel)
            continue
        try:
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copy2(src, dst, follow_symlinks=False)
        except OSError as exc:
            # The error names paths only (strerror + filename), never file content.
            raise CouldNotCheck(f"copying {rel!r} into the new worktree failed: "
                                f"{exc.strerror}")
        copied.append(rel)
    return sorted(copied), sorted(kept)


# --- subcommands --------------------------------------------------------------------------

def cmd_detect(repo, args):
    info = detect(repo)
    findings = info.pop("findings")
    return findings, info


def cmd_create(repo, args):
    if not SLUG_RE.match(args.slug):
        return [finding("usage", f"--slug must match {SLUG_RE.pattern}, got {args.slug!r}")], {}
    root = toplevel(repo)
    info = detect(repo)
    findings = info.pop("findings")
    if info["mode"] != "orca-worktree":
        return findings + [finding("not-orca-primary", "not an Orca primary checkout; "
                            "outside Orca this runs `git checkout -b` instead")], {}
    if findings:
        return findings, {}
    cli = info["cli"]

    base_rev = rev(root, args.base) or rev(root, f"origin/{args.base}")
    if base_rev is None:
        return [finding("bad-base", f"{args.base!r} does not resolve to a commit "
                        f"(tried {args.base!r} and 'origin/{args.base}')")], {}

    branch = f"flow/{args.slug}"
    if rev(root, f"refs/heads/{branch}") is not None:
        existing = worktree_branches(root).get(branch)
        if existing is not None:
            return finish(root, existing, branch, existing=True)
        return [finding("branch-exists", f"refs/heads/{branch} already exists but no "
                        "worktree holds it; Orca would silently suffix the new one — check "
                        "it out yourself, or set DEVFLOW_ORCA=0")], {}

    try:
        proc = subprocess.run([cli, "worktree", "create", "--name", args.slug, "--branch",
                               branch, "--base-branch", args.base, "--json"], cwd=root,
                              capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return [finding("orca-failed", "orca worktree create timed out after 300s")], {}
    if proc.returncode != 0:
        # Bounded tail (ledger round 1, Q1 → B): last 20 lines, each cut at 200 chars.
        tail = "\n".join(line[:200] for line in proc.stderr.strip().splitlines()[-20:])
        return [finding("orca-failed", f"orca worktree create exited {proc.returncode}: "
                        f"{tail} — if this checkout is not an Orca project, set "
                        "DEVFLOW_ORCA=0 to branch in place")], {}
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return [finding("orca-failed", f"orca worktree create produced invalid JSON: "
                        f"{exc}")], {}

    reported_branch = first_present(payload, BRANCH_KEYS)
    if reported_branch is not None:
        reported_branch = reported_branch.removeprefix("refs/heads/")
        if reported_branch != branch:
            return [finding("branch-renamed", f"orca created {reported_branch!r} instead "
                            f"of {branch!r}; the branch name was already taken")], {}

    reported_path = first_present(payload, PATH_KEYS)
    if reported_path is not None:
        reported_path = translate_unc(reported_path)
    listed_path = worktree_branches(root).get(branch)
    if reported_path is not None and listed_path is not None and \
            os.path.realpath(reported_path) == listed_path:
        path, path_source = listed_path, "orca-json"
    elif listed_path is not None:
        path, path_source = listed_path, "git-worktree-list"
    else:
        return [finding("worktree-not-found", f"{branch} is not registered in "
                        "git worktree list after orca worktree create")], {}

    return finish(root, path, branch, existing=False, path_source=path_source)


def finish(root, path, branch, **extra):
    """Run the `.worktreeinclude` backstop on a new or reused worktree, so a retry after a
    failed copy completes it rather than reporting success with files still missing."""
    try:
        copied, kept = copy_worktreeinclude(root, path)
    except CouldNotCheck as exc:
        # The worktree exists; say where, so the human can finish the copy by hand.
        return [finding("copy-failed", str(exc))], {"path": path, "branch": branch, **extra}
    return [], {"path": path, "branch": branch, **extra, "copied": copied, "kept": kept}


COMMANDS = {"detect": cmd_detect, "create": cmd_create}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    detect_p = sub.add_parser("detect")
    detect_p.add_argument("--repo", required=True)
    create_p = sub.add_parser("create")
    create_p.add_argument("--repo", required=True)
    create_p.add_argument("--slug", required=True)
    create_p.add_argument("--base", required=True)
    args = parser.parse_args(argv)
    result = {"command": args.command}
    try:
        repo = toplevel(args.repo)
        findings, extra = COMMANDS[args.command](repo, args)
        result.update(extra)
    except CouldNotCheck as exc:
        findings = [finding("could-not-check", str(exc))]
    result["ok"] = not findings
    result["findings"] = findings
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
