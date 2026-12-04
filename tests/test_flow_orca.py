"""Tests for flow-orca.py — Orca detection and worktree creation.

Each test builds a throwaway git repo and drives the script as a subprocess, the way the
four skills' Orca worktree clause would. A stub Orca CLI (written into a temp bin dir,
selected via ORCA_CLI_COMMAND) stands in for the real `orca` binary: it records its argv,
creates a real git worktree with `git worktree add`, and prints JSON shaped per a mode env
var — the live shapes seen from the real CLI (`unc`), a shape with none of the known keys
(`oddkeys`), a renamed branch (`rename`), a non-zero exit (`fail`), and Orca's own
`.worktreeinclude` copy landing before ours does (`precopy`).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins/devflow/scripts/flow-orca.py"

GIT_BIN_DIR = os.path.dirname(shutil.which("git"))

# A clean slate: isolate from the developer's git config, give CI an identity to commit
# with, and strip any Orca env the host session happens to be running under — every test
# sets exactly the Orca signals it means to test, nothing inherited.
BASE_ENV = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid",
               PATH=GIT_BIN_DIR)
for _key in ("ORCA_WORKTREE_ID", "ORCA_TERMINAL_HANDLE", "ORCA_CLI_COMMAND", "DEVFLOW_ORCA",
             "ORCA_AGENT_HOOK_TOKEN", "ORCA_STUB_MODE", "ORCA_STUB_ARGV_FILE"):
    BASE_ENV.pop(_key, None)

# The stub CLI: argv recorded to ORCA_STUB_ARGV_FILE, then a real worktree via plain git,
# then a JSON shape on stdout per ORCA_STUB_MODE. Written to disk as-is in setUp.
STUB_SOURCE = r"""#!/usr/bin/env python3
import json
import os
import subprocess
import sys

argv_file = os.environ.get("ORCA_STUB_ARGV_FILE")
if argv_file:
    with open(argv_file, "w") as fh:
        fh.write("\n".join(sys.argv[1:]))

mode = os.environ.get("ORCA_STUB_MODE", "success")
if mode == "fail":
    sys.stderr.write("stub: boom, worktree create failed\n")
    sys.exit(1)
if mode == "failnoisy":
    # 25 numbered lines, each far past the 200-char cap: only the last 20 may survive.
    sys.stderr.write("".join(f"L{i:02d}" + "x" * 500 + "\n" for i in range(25)))
    sys.exit(3)

args = sys.argv[1:]
name = args[args.index("--name") + 1]
branch = args[args.index("--branch") + 1]
base = args[args.index("--base-branch") + 1]

root = os.getcwd()
target = os.path.join(os.path.dirname(root), name + "-wt")
if mode != "ghost":
    # "ghost": Orca reports a worktree that git never registered.
    subprocess.run(["git", "worktree", "add", "-b", branch, target, base], cwd=root,
                   check=True, capture_output=True)

if mode == "precopy" and os.path.exists(os.path.join(root, ".env")):
    with open(os.path.join(target, ".env"), "w") as fh:
        fh.write("orca-placed-content\n")

if mode == "blockdir":
    # A plain file where the copy needs a directory: our copy step must fail loudly.
    with open(os.path.join(target, ".env.d"), "w") as fh:
        fh.write("not a dir\n")

if mode == "oddkeys":
    payload = {"ok": True, "data": {"irrelevant": "x"}}
elif mode == "rename":
    payload = {"ok": True, "result": {"worktree": {
        "path": target, "branch": "refs/heads/" + branch + "-2"}}}
elif mode == "unc":
    unc = "\\\\wsl.localhost\\SomeDistro" + target.replace("/", "\\")
    payload = {"ok": True, "result": {"worktree": {
        "path": unc, "branch": "refs/heads/" + branch}}}
else:
    payload = {"ok": True, "result": {"worktree": {
        "path": target, "branch": "refs/heads/" + branch}}}

print(json.dumps(payload))
"""


def git(cwd, *args):
    out = subprocess.run(["git", *args], cwd=cwd, env=BASE_ENV, capture_output=True, text=True)
    if out.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {out.stderr}")
    return out.stdout.strip()


class OrcaRepo(unittest.TestCase):
    """A main checkout, plus a stub Orca CLI sitting in its own bin dir on PATH."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="flow-orca-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = os.path.join(self.tmp, "work")
        os.makedirs(self.repo)
        git(self.repo, "init", "-q", "-b", "main")
        Path(self.repo, "README.md").write_text("x\n")
        git(self.repo, "add", "README.md")
        git(self.repo, "commit", "-q", "-m", "init")

        self.bindir = os.path.join(self.tmp, "bin")
        os.makedirs(self.bindir)
        self.stub_name = "orca-stub"
        stub = Path(self.bindir, self.stub_name)
        stub.write_text(STUB_SOURCE)
        stub.chmod(0o755)
        self.argv_file = os.path.join(self.tmp, "argv.txt")

    def env(self, **overrides):
        merged = dict(BASE_ENV)
        merged.update(overrides)
        return merged

    def orca_env(self, mode="success", **overrides):
        merged = self.env(ORCA_WORKTREE_ID="w1", ORCA_CLI_COMMAND=self.stub_name,
                          ORCA_STUB_MODE=mode, ORCA_STUB_ARGV_FILE=self.argv_file,
                          PATH=self.bindir + os.pathsep + GIT_BIN_DIR)
        merged.update(overrides)
        return merged

    def detect(self, repo, env):
        proc = subprocess.run([sys.executable, str(SCRIPT), "detect", "--repo", repo],
                              env=env, capture_output=True, text=True)
        return proc.returncode, json.loads(proc.stdout), proc.stderr

    def create(self, repo, slug, base, env):
        proc = subprocess.run([sys.executable, str(SCRIPT), "create", "--repo", repo,
                               "--slug", slug, "--base", base], env=env,
                              capture_output=True, text=True)
        return proc.returncode, json.loads(proc.stdout), proc.stderr

    def codes(self, result):
        return {f["kind"] for f in result["findings"]}


class DetectTest(OrcaRepo):
    def test_in_place_with_no_orca_env(self):
        rc, result, _ = self.detect(self.repo, self.env())
        self.assertEqual(rc, 0, result)
        self.assertEqual(result["mode"], "in-place")
        self.assertFalse(result["orca"])
        self.assertTrue(result["primary"])
        self.assertEqual(result["source"], "none")
        self.assertEqual(result["findings"], [])

    def test_orca_worktree_in_a_primary_checkout(self):
        rc, result, _ = self.detect(self.repo, self.orca_env())
        self.assertEqual(rc, 0, result)
        self.assertEqual(result["mode"], "orca-worktree")
        self.assertTrue(result["orca"])
        self.assertTrue(result["primary"])
        self.assertEqual(result["source"], "env")
        self.assertIsNotNone(result["cli"])

    def test_in_place_from_a_linked_worktree(self):
        side = os.path.join(self.tmp, "side")
        git(self.repo, "worktree", "add", "-q", "-b", "side", side)
        rc, result, _ = self.detect(side, self.orca_env())
        self.assertEqual(rc, 0, result)
        self.assertTrue(result["orca"])
        self.assertFalse(result["primary"])
        self.assertEqual(result["mode"], "in-place")

    def test_override_zero_wins_over_env(self):
        rc, result, _ = self.detect(self.repo, self.orca_env(DEVFLOW_ORCA="0"))
        self.assertEqual(rc, 0, result)
        self.assertFalse(result["orca"])
        self.assertEqual(result["source"], "override")
        self.assertEqual(result["mode"], "in-place")

    def test_bogus_override_is_a_finding(self):
        rc, result, _ = self.detect(self.repo, self.env(DEVFLOW_ORCA="banana"))
        self.assertEqual(rc, 1)
        self.assertIn("bad-override", self.codes(result))

    def test_empty_but_present_signal_counts(self):
        rc, result, _ = self.detect(self.repo, self.orca_env(ORCA_WORKTREE_ID=""))
        self.assertEqual(rc, 0, result)
        self.assertTrue(result["orca"])
        self.assertEqual(result["source"], "env")

    def test_no_orca_cli_is_a_finding(self):
        rc, result, _ = self.detect(self.repo, self.env(ORCA_WORKTREE_ID="w1"))
        self.assertEqual(rc, 1)
        self.assertIn("no-orca-cli", self.codes(result))

    def test_could_not_check_on_git_failure(self):
        missing = os.path.join(self.tmp, "nope")
        proc = subprocess.run([sys.executable, str(SCRIPT), "detect", "--repo", missing],
                              env=self.env(), capture_output=True, text=True)
        result = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("could-not-check", self.codes(result))


class CreateTest(OrcaRepo):
    def test_refuses_outside_orca(self):
        rc, result, _ = self.create(self.repo, "a-slug", "main", self.env())
        self.assertEqual(rc, 1)
        self.assertIn("not-orca-primary", self.codes(result))

    def test_exact_argv(self):
        rc, result, _ = self.create(self.repo, "my-slug", "main", self.orca_env())
        self.assertEqual(rc, 0, result)
        argv = Path(self.argv_file).read_text().splitlines()
        self.assertEqual(argv, ["worktree", "create", "--name", "my-slug", "--branch",
                               "flow/my-slug", "--base-branch", "main", "--json"])

    def test_unc_path_is_translated(self):
        rc, result, _ = self.create(self.repo, "unc-slug", "main", self.orca_env("unc"))
        self.assertEqual(rc, 0, result)
        self.assertEqual(result["path_source"], "orca-json")
        expected = os.path.realpath(os.path.join(self.tmp, "unc-slug-wt"))
        self.assertEqual(result["path"], expected)
        self.assertTrue(os.path.isdir(expected))

    def test_oddkeys_falls_back_to_git_worktree_list(self):
        rc, result, _ = self.create(self.repo, "odd-slug", "main", self.orca_env("oddkeys"))
        self.assertEqual(rc, 0, result)
        self.assertEqual(result["path_source"], "git-worktree-list")
        expected = os.path.realpath(os.path.join(self.tmp, "odd-slug-wt"))
        self.assertEqual(result["path"], expected)

    def test_branch_renamed_is_a_finding(self):
        rc, result, _ = self.create(self.repo, "ren-slug", "main", self.orca_env("rename"))
        self.assertEqual(rc, 1)
        self.assertIn("branch-renamed", self.codes(result))

    def test_orca_failure_is_a_finding(self):
        rc, result, _ = self.create(self.repo, "fail-slug", "main", self.orca_env("fail"))
        self.assertEqual(rc, 1)
        self.assertIn("orca-failed", self.codes(result))

    def test_branch_exists_with_no_worktree_is_a_finding(self):
        git(self.repo, "branch", "flow/dup-slug")
        rc, result, _ = self.create(self.repo, "dup-slug", "main", self.orca_env())
        self.assertEqual(rc, 1)
        self.assertIn("branch-exists", self.codes(result))
        self.assertFalse(os.path.exists(self.argv_file))

    def test_existing_worktree_is_reused(self):
        existing = os.path.join(self.tmp, "existing-wt")
        git(self.repo, "worktree", "add", "-q", "-b", "flow/exist-slug", existing)
        rc, result, _ = self.create(self.repo, "exist-slug", "main", self.orca_env())
        self.assertEqual(rc, 0, result)
        self.assertTrue(result["existing"])
        self.assertEqual(result["path"], os.path.realpath(existing))
        self.assertFalse(os.path.exists(self.argv_file))

    def test_existing_worktree_still_gets_the_backstop_copy(self):
        existing = os.path.join(self.tmp, "existing-wt")
        git(self.repo, "worktree", "add", "-q", "-b", "flow/exist-slug", existing)
        Path(self.repo, ".env").write_text("TOPSECRET=shh\n")
        rc, result, stderr = self.create(self.repo, "exist-slug", "main", self.orca_env())
        self.assertEqual(rc, 0, result)
        self.assertEqual(result["copied"], [".env"])
        self.assertTrue(Path(existing, ".env").exists())
        self.assertFalse(os.path.exists(self.argv_file))
        self.assertNotIn("TOPSECRET", json.dumps(result) + stderr)

    def test_git_failure_on_branch_check_is_could_not_check(self):
        # A git shim that fails (rc 128) only on the existing-branch lookup: that must read
        # as could-not-check, never as "branch absent" followed by an Orca call.
        shim_dir = os.path.join(self.tmp, "shim")
        os.makedirs(shim_dir)
        shim = Path(shim_dir, "git")
        shim.write_text("#!/bin/sh\ncase \"$*\" in *refs/heads/flow/*) "
                        "echo 'fatal: simulated' >&2; exit 128;; esac\n"
                        f"exec {shutil.which('git')} \"$@\"\n")
        shim.chmod(0o755)
        env = self.orca_env(PATH=os.pathsep.join([shim_dir, self.bindir, GIT_BIN_DIR]))
        rc, result, _ = self.create(self.repo, "shim-slug", "main", env)
        self.assertEqual(rc, 1, result)
        self.assertEqual(self.codes(result), {"could-not-check"})
        self.assertFalse(os.path.exists(self.argv_file))

    def test_copy_refused_through_a_symlinked_parent(self):
        outside = os.path.join(self.tmp, "outside")
        os.makedirs(outside)
        git(self.repo, "checkout", "-q", "-b", "evil")
        os.symlink(outside, os.path.join(self.repo, "config"))
        git(self.repo, "add", "config")
        git(self.repo, "commit", "-q", "-m", "symlinked parent")
        git(self.repo, "checkout", "-q", "main")
        os.makedirs(os.path.join(self.repo, "config"))
        Path(self.repo, "config", ".env").write_text("TOPSECRET=shh\n")
        rc, result, stderr = self.create(self.repo, "evil-slug", "evil", self.orca_env())
        self.assertEqual(rc, 1, result)
        self.assertEqual(self.codes(result), {"copy-failed"})
        self.assertEqual(os.listdir(outside), [])
        self.assertNotIn("TOPSECRET", json.dumps(result) + stderr)

    def test_orca_stderr_tail_is_bounded(self):
        rc, result, _ = self.create(self.repo, "noisy-slug", "main", self.orca_env("failnoisy"))
        self.assertEqual(rc, 1)
        detail = result["findings"][0]["detail"]
        for i in range(5, 25):
            self.assertIn(f"L{i:02d}", detail)
        for i in range(5):
            self.assertNotIn(f"L{i:02d}", detail)
        self.assertNotIn("x" * 201, detail)

    def test_unregistered_path_is_never_returned(self):
        rc, result, _ = self.create(self.repo, "ghost-slug", "main", self.orca_env("ghost"))
        self.assertEqual(rc, 1, result)
        self.assertEqual(self.codes(result), {"worktree-not-found"})
        self.assertNotIn("path", result)

    def test_env_copied_and_secret_hidden_from_output(self):
        Path(self.repo, ".env").write_text("TOPSECRET=shh\n")
        rc, result, stderr = self.create(self.repo, "copy-slug", "main", self.orca_env())
        self.assertEqual(rc, 0, result)
        self.assertEqual(result["copied"], [".env"])
        self.assertEqual(result["kept"], [])
        dest = Path(result["path"], ".env")
        self.assertEqual(dest.read_text(), "TOPSECRET=shh\n")
        self.assertNotIn("TOPSECRET", json.dumps(result))
        self.assertNotIn("TOPSECRET", stderr)

    def test_copy_failure_is_a_finding_naming_the_worktree(self):
        os.makedirs(Path(self.repo, ".env.d"))
        Path(self.repo, ".env.d", "local").write_text("TOPSECRET=shh\n")
        rc, result, stderr = self.create(self.repo, "block-slug", "main",
                                         self.orca_env("blockdir"))
        self.assertEqual(rc, 1, result)
        self.assertEqual([f["kind"] for f in result["findings"]], ["copy-failed"])
        self.assertEqual(result["branch"], "flow/block-slug")
        self.assertTrue(os.path.isdir(result["path"]))
        self.assertNotIn("TOPSECRET", json.dumps(result) + stderr)

    def test_env_kept_when_already_present(self):
        Path(self.repo, ".env").write_text("TOPSECRET=shh\n")
        rc, result, stderr = self.create(self.repo, "kept-slug", "main",
                                         self.orca_env("precopy"))
        self.assertEqual(rc, 0, result)
        self.assertEqual(result["kept"], [".env"])
        self.assertEqual(result["copied"], [])
        dest = Path(result["path"], ".env")
        self.assertEqual(dest.read_text(), "orca-placed-content\n")
        self.assertNotIn("TOPSECRET", json.dumps(result))
        self.assertNotIn("TOPSECRET", stderr)

    def test_worktreeinclude_overrides_defaults(self):
        Path(self.repo, ".env").write_text("x\n")
        Path(self.repo, "secrets.local").write_text("y\n")
        Path(self.repo, ".worktreeinclude").write_text("secrets.local\n")
        rc, result, _ = self.create(self.repo, "wti-slug", "main", self.orca_env())
        self.assertEqual(rc, 0, result)
        self.assertEqual(result["copied"], ["secrets.local"])
        self.assertFalse(Path(result["path"], ".env").exists())


SKILLS = ["flow-new", "flow-execute", "flow-harden", "flow-quick"]


class SkillRoutesTest(unittest.TestCase):
    def test_each_skill_points_at_the_orca_contract(self):
        for name in SKILLS:
            text = (ROOT / f"plugins/devflow/skills/{name}/SKILL.md").read_text()
            self.assertTrue("flow-orca.py" in text or "Orca worktrees" in text,
                            f"{name}/SKILL.md names neither flow-orca.py nor Orca worktrees")

    def test_flow_new_keeps_its_in_place_branch_command(self):
        text = (ROOT / "plugins/devflow/skills/flow-new/SKILL.md").read_text()
        self.assertIn("git checkout -b flow/<project-slug> <base>", text)


if __name__ == "__main__":
    unittest.main()
