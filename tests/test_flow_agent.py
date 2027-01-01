import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "plugins/devflow/scripts/flow-agent.py"
SPEC = importlib.util.spec_from_file_location("flow_agent", BRIDGE)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


GOOD = {
    "status": "COMPLETED", "summary": "done", "artifacts": ["result.md"],
    "completed": ["abc123"], "checkpoint": None, "error": None,
}


class FlowAgentTests(unittest.TestCase):
    """protects: a user-visible behaviour through a real entry point, and the contract with
    the peer CLIs (argv, environment, result envelope, unattended stops)."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.repo = self.base / "repo"
        (self.repo / ".git").mkdir(parents=True)
        self.prompt = self.base / "prompt.md"
        self.prompt.write_text("Do the bounded role.", encoding="utf-8")
        self.bin = self.base / "bin"
        self.bin.mkdir()
        # The bridge reads folder trust from ~/.claude.json; never the developer's own.
        self.home = self.base / "home"
        self.home.mkdir()
        self.trust(self.repo)

    def trust(self, *folders, accepted=True):
        (self.home / ".claude.json").write_text(json.dumps({"projects": {
            str(f.resolve()): {"hasTrustDialogAccepted": accepted} for f in folders}}),
            encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def fake(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)

    def config(self, provider):
        planning = self.repo / ".planning"
        planning.mkdir(exist_ok=True)
        (planning / "config.json").write_text(
            json.dumps({"agents": {"provider": provider}}), encoding="utf-8")

    def run_bridge(self, provider, role, extra_env=None, host=None, stdin="", args=()):
        env = os.environ.copy()
        env["PATH"] = str(self.bin) + os.pathsep + env.get("PATH", "")
        env["HOME"] = str(self.home)
        env.update(extra_env or {})
        # Default the host to the other CLI so the bridge is genuinely cross-provider.
        host = host or ("claude" if provider == "codex" else "codex")
        command = [sys.executable, str(BRIDGE), "--host", host, "--role", role,
                   "--repo", str(self.repo), "--prompt-file", str(self.prompt)]
        if provider is not None:
            command += ["--provider", provider]
        command += list(args)
        run = subprocess.run(command, text=True, capture_output=True, env=env, input=stdin)
        return run, json.loads(run.stdout)

    def test_codex_read_only_and_structured_result(self):
        result = json.dumps(GOOD).replace("'", "'\\''")
        self.fake("codex", f"printf '%s' '{result}'")
        run, value = self.run_bridge("codex", "reviewer")
        self.assertEqual(0, run.returncode)
        self.assertEqual(GOOD, value)

    def test_claude_write_result_envelope(self):
        outer = json.dumps({"structured_output": GOOD}).replace("'", "'\\''")
        self.fake("claude", f"printf '%s' '{outer}'")
        run, value = self.run_bridge("claude", "executor")
        self.assertEqual(0, run.returncode)
        self.assertEqual(GOOD, value)

    def test_missing_binary_fails_closed(self):
        run, value = self.run_bridge("codex", "reviewer", {"PATH": str(self.bin)})
        self.assertNotEqual(0, run.returncode)
        self.assertEqual("FAILED", value["status"])
        self.assertIn("not installed", value["error"])

    def test_nonzero_exit_does_not_echo_stderr(self):
        self.fake("claude", "echo 'secret repository context' >&2\nexit 7")
        run, value = self.run_bridge("claude", "planner")
        self.assertNotEqual(0, run.returncode)
        self.assertNotIn("secret repository context", run.stdout + run.stderr)
        self.assertIn("status 7", value["error"])

    def test_malformed_output_fails_closed(self):
        self.fake("codex", "printf 'not-json'")
        run, value = self.run_bridge("codex", "mapper")
        self.assertNotEqual(0, run.returncode)
        self.assertIn("malformed", value["error"])

    def test_commands_never_bypass_permissions(self):
        schema = self.base / "schema.json"
        codex = MODULE.build_command("codex", "executor", self.repo, "task", schema)
        claude = MODULE.build_command("claude", "reviewer", self.repo, "task", schema)
        command = " ".join(codex + claude)
        self.assertNotIn("dangerously", command)
        self.assertNotIn("yolo", command)
        self.assertIn("workspace-write", codex)
        self.assertIn("plan", claude)

    def git_repo(self, *remotes):
        repo = self.base / "gitrepo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        for name, url in remotes:
            subprocess.run(["git", "-C", str(repo), "remote", "add", name, url], check=True)
        return repo

    def test_claude_peer_ignores_project_settings_in_third_party_clone(self):
        schema = self.base / "schema.json"
        for remotes in ([("origin", "https://github.com/someone-else/tool.git")],
                        [("origin", "git@github.com:someone-else/tool.git"),
                         ("upstream", "https://gitlab.com/InformativeResearch/tool.git")],
                        []):
            with self.subTest(remotes=remotes):
                repo = self.git_repo(*remotes)
                command = MODULE.build_command("claude", "reviewer", repo, "task", schema)
                self.assertEqual("user", command[command.index("--setting-sources") + 1])
                self.assertEqual("task", command[-1].rsplit("\n", 1)[-1])
                subprocess.run(["rm", "-rf", str(repo)], check=True)

    def test_claude_peer_keeps_project_settings_in_our_repos(self):
        schema = self.base / "schema.json"
        for remotes in ([("origin", "https://github.com/jbrianfrancis-ir/devflow.git")],
                        [("origin", "git@github.com:someone-else/fork.git"),
                         ("upstream", "ssh://git@github.com/InformativeResearch/IR.WebAPI")]):
            with self.subTest(remotes=remotes):
                repo = self.git_repo(*remotes)
                command = MODULE.build_command("claude", "reviewer", repo, "task", schema)
                self.assertNotIn("--setting-sources", command)
                subprocess.run(["rm", "-rf", str(repo)], check=True)
        codex = MODULE.build_command("codex", "reviewer", self.git_repo(), "task", schema)
        self.assertNotIn("--setting-sources", codex)

    def test_model_is_passed_through_and_optional(self):
        schema = self.base / "schema.json"
        for provider in ("codex", "claude"):
            plain = MODULE.build_command(provider, "executor", self.repo, "task", schema)
            self.assertNotIn("--model", plain)
            tiered = MODULE.build_command(provider, "executor", self.repo, "task",
                                          schema, "some-model")
            self.assertEqual("some-model", tiered[tiered.index("--model") + 1])
            # The prompt must stay last: codex exec takes it positionally.
            self.assertEqual(plain[-1], tiered[-1])

    def test_provider_precedence_and_native_resolution(self):
        self.assertEqual("codex", MODULE.resolve_provider(None, None, "codex"))
        self.assertEqual("claude", MODULE.resolve_provider(None, "claude", "codex"))
        self.assertEqual("codex", MODULE.resolve_provider("codex", "claude", "claude"))
        with self.assertRaises(ValueError):
            MODULE.resolve_provider(None, "other", "codex")

    def test_project_config_supplies_provider_when_flag_omitted(self):
        self.config("codex")
        self.fake("codex", f"printf '%s' '{json.dumps(GOOD)}'")
        run, value = self.run_bridge(None, "reviewer", host="claude")
        self.assertEqual(0, run.returncode)
        self.assertEqual(GOOD, value)

    def test_command_flag_overrides_project_config(self):
        self.config("codex")
        outer = json.dumps({"structured_output": GOOD})
        self.fake("claude", f"printf '%s' '{outer}'")
        run, value = self.run_bridge("claude", "reviewer", host="codex")
        self.assertEqual(0, run.returncode)
        self.assertEqual(GOOD, value)

    def test_native_never_starts_a_second_cli(self):
        # Both the explicit flag and the bare default resolve to the host.
        for provider in (None, "native"):
            run, value = self.run_bridge(provider, "reviewer", host="codex")
            self.assertNotEqual(0, run.returncode)
            self.assertIn("spawn an in-host agent", value["error"])

    def test_malformed_project_config_is_ignored(self):
        planning = self.repo / ".planning"
        planning.mkdir(exist_ok=True)
        (planning / "config.json").write_text("{not json", encoding="utf-8")
        run, value = self.run_bridge(None, "reviewer", host="codex")
        self.assertIn("spawn an in-host agent", value["error"])

    def test_scratch_role_roots_prober_at_workdir_not_repo(self):
        # `flow-agent.py`'s SCRATCH_ROLES rooting: codex genuinely sandboxes the peer
        # there (`--sandbox`/`--cd`); claude has no directory-scoping flag for it, so
        # the repo path must never appear in its argv either way.
        schema = self.base / "schema.json"
        for provider in ("codex", "claude"):
            argv = MODULE.build_command(provider, "prober", self.repo, "task", schema,
                                        workdir=self.base)
            self.assertNotIn(str(self.repo), argv)
            if provider == "codex":
                self.assertEqual(str(self.base), argv[argv.index("--cd") + 1])
                self.assertEqual("workspace-write", argv[argv.index("--sandbox") + 1])
            else:
                self.assertNotIn("--cd", argv)
                self.assertNotIn("--add-dir", argv)
                self.assertNotIn("--sandbox", argv)

    def test_prober_is_a_scratch_and_write_role(self):
        self.assertIn("prober", MODULE.WRITE_ROLES)
        self.assertIn("prober", MODULE.SCRATCH_ROLES)
        self.assertTrue(MODULE.SCRATCH_ROLES.issubset(MODULE.WRITE_ROLES))

    def test_non_scratch_roles_still_root_at_the_repo(self):
        schema = self.base / "schema.json"
        codex_write = MODULE.build_command("codex", "executor", self.repo, "task", schema)
        self.assertEqual(str(self.repo), codex_write[codex_write.index("--cd") + 1])
        self.assertEqual("workspace-write", codex_write[codex_write.index("--sandbox") + 1])
        codex_read = MODULE.build_command("codex", "verifier", self.repo, "task", schema)
        self.assertEqual(str(self.repo), codex_read[codex_read.index("--cd") + 1])
        self.assertEqual("read-only", codex_read[codex_read.index("--sandbox") + 1])
        claude_write = MODULE.build_command("claude", "executor", self.repo, "task", schema)
        self.assertIn(str(self.repo), claude_write[-1])
        self.assertEqual("acceptEdits",
                         claude_write[claude_write.index("--permission-mode") + 1])
        claude_read = MODULE.build_command("claude", "verifier", self.repo, "task", schema)
        self.assertIn(str(self.repo), claude_read[-1])
        self.assertEqual("plan", claude_read[claude_read.index("--permission-mode") + 1])

    def test_peer_stdin_is_closed(self):
        # codex exec consumes a non-TTY stdin; a leaked pipe would block until timeout.
        result = json.dumps(GOOD).replace("'", "'\\''")
        self.fake("codex", f"if read leaked; then printf 'LEAKED'; "
                           f"else printf '%s' '{result}'; fi")
        run, value = self.run_bridge("codex", "reviewer", stdin="leaked data\n")
        self.assertEqual(0, run.returncode)
        self.assertEqual(GOOD, value)

    def recording_peer(self, name):
        """Fake peer that writes its argv, one per line, then returns a valid result."""
        self.argv_log = self.base / "argv.txt"
        result = json.dumps(GOOD if name == "codex" else {"structured_output": GOOD})
        self.fake(name, f'for a in "$@"; do printf \'%s\\n\' "$a"; done > "{self.argv_log}"\n'
                        f"printf '%s' '{result}'")

    def peer_argv(self):
        return self.argv_log.read_text(encoding="utf-8").split("\n")

    def effort_config(self, effort):
        planning = self.repo / ".planning"
        planning.mkdir(exist_ok=True)
        (planning / "config.json").write_text(
            json.dumps({"agents": {"effort": effort}}), encoding="utf-8")

    def flag(self, name):
        argv = self.peer_argv()
        return argv[argv.index(name) + 1] if name in argv else None

    def test_claude_defaults_to_opus_at_high_effort(self):
        self.recording_peer("claude")
        for args in ([], ["--model", "default"]):
            run, value = self.run_bridge("claude", "reviewer", args=args)
            self.assertEqual(0, run.returncode, value)
            self.assertEqual(("opus", "high"), (self.flag("--model"), self.flag("--effort")))

    def test_explicit_model_and_effort_win(self):
        self.recording_peer("claude")
        run, value = self.run_bridge("claude", "reviewer",
                                     args=["--model", "sonnet", "--effort", "low"])
        self.assertEqual(0, run.returncode, value)
        self.assertEqual(("sonnet", "low"), (self.flag("--model"), self.flag("--effort")))
        self.assertEqual(1, self.peer_argv().count("--model"))

    def test_codex_gets_no_default_model_effort_or_trust_check(self):
        self.recording_peer("codex")
        self.trust(self.repo, accepted=False)
        run, value = self.run_bridge("codex", "reviewer")
        self.assertEqual(0, run.returncode, value)
        self.assertEqual((None, None), (self.flag("--model"), self.flag("--effort")))
        self.assertEqual("", run.stderr)

    def test_subagent_cap_is_set_for_the_claude_child_only(self):
        name = "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS"
        seen = self.base / "env.txt"
        for provider, outer, expected in (("claude", {"structured_output": GOOD}, "20"),
                                          ("codex", GOOD, "7")):
            self.fake(provider, f'printf %s "${name}" > "{seen}"\n'
                                f"printf '%s' '{json.dumps(outer)}'")
            run, value = self.run_bridge(provider, "reviewer", {name: "7"})
            self.assertEqual(0, run.returncode, value)
            self.assertEqual(expected, seen.read_text(encoding="utf-8"), provider)
        # In-process: main() must leave its own environment alone.
        self.fake("claude", f"printf '%s' '{json.dumps({'structured_output': GOOD})}'")
        argv = ["flow-agent.py", "--host", "codex", "--provider", "claude", "--role", "reviewer",
                "--repo", str(self.repo), "--prompt-file", str(self.prompt)]
        env = {"PATH": str(self.bin) + os.pathsep + os.environ["PATH"], "HOME": str(self.home)}
        with mock.patch.dict(os.environ, env), mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            os.environ.pop(name, None)
            before = dict(os.environ)
            self.assertEqual(0, MODULE.main())
            self.assertEqual(before, dict(os.environ))

    def claude_says(self, outer, stderr="", code=0):
        text = outer if isinstance(outer, str) else json.dumps(outer)
        self.fake("claude", f"touch '{self.base}/spawned'\nprintf '%s' '{stderr}' >&2\n"
                            f"printf '%s' '{text}'\nexit {code}")

    def test_model_used_is_logged_to_stderr_and_stdout_is_unchanged(self):
        self.claude_says({"structured_output": GOOD, "is_error": False, "earlier_results": [1],
                          "modelUsage": {"claude-opus-5-6": {}, "claude-haiku-5-5": {}}})
        run, _ = self.run_bridge("claude", "reviewer")
        self.assertEqual("flow-agent: claude model used: claude-opus-5-6, claude-haiku-5-5; "
                         "effort: high\n", run.stderr)
        self.assertEqual(json.dumps(GOOD, separators=(",", ":")) + "\n", run.stdout)
        self.claude_says({"structured_output": GOOD})
        run, _ = self.run_bridge("claude", "reviewer", args=["--effort", "low"])
        self.assertEqual("flow-agent: claude model used: unknown; effort: low\n", run.stderr)

    def test_untrusted_folder_is_refused_without_launching(self):
        self.claude_says({"structured_output": GOOD})
        spawned = self.base / "spawned"
        for setup in (lambda: self.trust(self.repo, accepted=False),
                      lambda: self.trust(self.bin),
                      lambda: (self.home / ".claude.json").write_text("{}")):
            setup()
            before = (self.home / ".claude.json").read_bytes()
            run, value = self.run_bridge("claude", "reviewer")
            self.assertEqual((2, "FAILED"), (run.returncode, value["status"]))
            self.assertIn(f"folder {self.repo.resolve()} is not trusted", value["error"])
            self.assertFalse(spawned.exists(), "peer launched in an untrusted folder")
            self.assertEqual(before, (self.home / ".claude.json").read_bytes())

    def test_trusted_parent_or_unreadable_trust_file_launches(self):
        self.claude_says({"structured_output": GOOD})
        config = self.home / ".claude.json"
        for setup in (lambda: self.trust(self.base), lambda: config.write_text("{not json"),
                      config.unlink):
            setup()
            run, value = self.run_bridge("claude", "reviewer")
            self.assertEqual((0, GOOD), (run.returncode, value))

    def test_scratch_role_runs_without_folder_trust(self):
        self.claude_says({"structured_output": GOOD})
        self.trust(self.repo, accepted=False)
        run, value = self.run_bridge("claude", "prober", {"TMPDIR": str(self.base)})
        self.assertEqual((0, GOOD), (run.returncode, value))

    def test_only_the_bridges_own_scratch_dir_is_exempt(self):
        # Same place and same name as the bridge's scratch dir, but the caller's folder.
        self.claude_says({"structured_output": GOOD})
        self.repo = self.base / "devflow-agent-x" / "scratch"
        (self.repo / ".git").mkdir(parents=True)
        run, value = self.run_bridge("claude", "executor", {"TMPDIR": str(self.base)})
        self.assertEqual((2, "FAILED"), (run.returncode, value["status"]))
        self.assertIn("is not trusted", value["error"])
        self.assertFalse((self.base / "spawned").exists())

    def linked_worktree(self):
        main, linked = self.git_repo(), self.base / "tasks" / "linked"
        for args in (["-c", "user.name=t", "-c", "user.email=t@example.invalid",
                      "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "x"],
                     ["worktree", "add", "-q", "--detach", str(linked)]):
            subprocess.run(["git", "-C", str(main), *args], check=True, capture_output=True)
        return main, linked

    def test_linked_worktree_of_a_trusted_main_checkout_launches(self):
        self.claude_says({"structured_output": GOOD})
        main, self.repo = self.linked_worktree()
        self.trust(main)
        run, value = self.run_bridge("claude", "executor")
        self.assertEqual((0, GOOD), (run.returncode, value))

    def test_worktree_is_refused_unless_a_trusted_main_checkout_lists_it(self):
        self.claude_says({"structured_output": GOOD})
        main, linked = self.linked_worktree()
        # Hand-written .git files that borrow the trusted repo's git dir, its worktree entry,
        # or (own) its common dir through a git dir the folder's author wrote.
        own = self.base / "forged" / "own"
        own.mkdir(parents=True)
        for name, text in (("HEAD", "ref: refs/heads/x"), ("commondir", main / ".git"),
                           ("gitdir", self.base / "forged" / "c" / ".git")):
            (own / name).write_text(f"{text}\n", encoding="utf-8")
        forged = []
        for name, git_dir in (("a", main / ".git"), ("b", main / ".git/worktrees/linked"),
                              ("c", own)):
            folder = self.base / "forged" / name
            folder.mkdir(parents=True)
            (folder / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
            forged.append(folder)
        for trusted, folder in ((self.bin, linked), *((main, folder) for folder in forged)):
            with self.subTest(folder=folder.name):
                self.trust(trusted)
                self.repo = folder
                run, value = self.run_bridge("claude", "executor")
                self.assertEqual((2, "FAILED"), (run.returncode, value["status"]))
                self.assertIn(f"folder {folder.resolve()} is not trusted", value["error"])
                self.assertFalse((self.base / "spawned").exists())

    def test_unattended_stops_fail_even_on_exit_zero(self):
        trust = ("Ignoring 2 permissions.allow entries: this workspace has not been trusted. "
                 "Run Claude Code interactively here once and accept the trust dialog")
        account = ("This session was started with another account. To continue on the current "
                   "sign-in, add --allow-account-switch (same session)")
        prose = dict(GOOD, summary="reviewed the trust dialog code")
        for outer, stderr, stop in (
                ({"structured_output": GOOD, "is_error": True}, "", "is_error"),
                ({"structured_output": prose, "is_error": True, "result": "API Error: 529"},
                 "", "is_error"),
                ({"is_error": True, "result": account}, "", "account switch, is_error"),
                ({"is_error": False, "result": trust}, "", "folder trust"),
                ("", trust, "folder trust"), ("", account, "account switch")):
            for code in (0, 1):
                with self.subTest(stop=stop, code=code, stderr=bool(stderr)):
                    self.claude_says(outer, stderr, code)
                    run, value = self.run_bridge("claude", "reviewer")
                    self.assertEqual((2, "FAILED"), (run.returncode, value["status"]))
                    self.assertEqual(
                        f"claude peer exited with status 1 ({stop} stop)" if code
                        else f"claude peer stopped: {stop}" if "is_error" in stop
                        else "claude peer returned malformed structured output "
                             f"(possible {stop} stop)", value["error"])
                    self.assertNotIn("Claude Code", run.stdout + run.stderr)

    def test_finished_role_may_mention_a_stop(self):
        # A review of this very code talks about trust dialogs; that is not a stop.
        good = dict(GOOD, summary="reviewed the trust dialog and --allow-account-switch paths")
        self.claude_says({"structured_output": good, "is_error": False},
                         stderr="this workspace has not been trusted")
        run, value = self.run_bridge("claude", "reviewer")
        self.assertEqual((0, good), (run.returncode, value))

    def test_claude_effort_flag_reaches_the_peer(self):
        self.recording_peer("claude")
        run, value = self.run_bridge("claude", "executor", args=["--effort", "xhigh"])
        self.assertEqual(0, run.returncode, value)
        argv = self.peer_argv()
        self.assertEqual("xhigh", argv[argv.index("--effort") + 1])

    def test_effort_stays_before_the_prompt(self):
        schema = self.base / "schema.json"
        plain = MODULE.build_command("claude", "executor", self.repo, "task", schema)
        tiered = MODULE.build_command("claude", "executor", self.repo, "task", schema,
                                      effort="low")
        self.assertEqual("low", tiered[tiered.index("--effort") + 1])
        self.assertEqual(plain[-1], tiered[-1])

    def test_project_config_supplies_role_effort(self):
        self.effort_config({"reviewer": "low", "executor": "max"})
        self.recording_peer("claude")
        run, value = self.run_bridge("claude", "reviewer")
        self.assertEqual(0, run.returncode, value)
        argv = self.peer_argv()
        self.assertEqual("low", argv[argv.index("--effort") + 1])

    def test_effort_flag_overrides_project_config(self):
        self.effort_config({"reviewer": "low"})
        self.recording_peer("claude")
        run, value = self.run_bridge("claude", "reviewer", args=["--effort", "high"])
        self.assertEqual(0, run.returncode, value)
        argv = self.peer_argv()
        self.assertEqual("high", argv[argv.index("--effort") + 1])

    def test_inherit_and_other_roles_get_the_default(self):
        self.effort_config({"reviewer": "inherit", "executor": "max"})
        self.recording_peer("claude")
        run, value = self.run_bridge("claude", "reviewer")
        self.assertEqual(0, run.returncode, value)
        self.assertEqual("high", self.flag("--effort"))
        run, value = self.run_bridge("claude", "verifier", args=["--effort", "inherit"])
        self.assertEqual(0, run.returncode, value)
        self.assertEqual("high", self.flag("--effort"))

    def test_unsupported_effort_fails_before_dispatch(self):
        marker = self.base / "spawned"
        self.fake("claude", f"touch '{marker}'")
        for args, config in ((["--effort", "turbo"], None), ([], {"reviewer": "extreme"}),
                             ([], {"reviewer": 3})):
            if config is not None:
                self.effort_config(config)
            run, value = self.run_bridge("claude", "reviewer", args=args)
            self.assertEqual(2, run.returncode)
            self.assertIn("unsupported effort for claude", value["error"])
            self.assertFalse(marker.exists(), "peer spawned despite an unsupported effort")

    def test_codex_effort_is_refused_before_dispatch(self):
        marker = self.base / "spawned"
        self.fake("codex", f"touch '{marker}'")
        for args, config in ((["--effort", "high"], None), ([], {"reviewer": "high"})):
            if config is not None:
                self.effort_config(config)
            run, value = self.run_bridge("codex", "reviewer", args=args)
            self.assertEqual(2, run.returncode)
            self.assertEqual("effort for codex: unverified, not supported yet", value["error"])
            self.assertFalse(marker.exists(), "codex spawned despite an unverified effort")

    def test_shipped_agents_declare_no_effort(self):
        # Neutral defaults: effort is project-owned (agents.effort.<role>), never shipped.
        for agent in sorted((ROOT / "plugins/devflow/agents").glob("flow-*.md")):
            frontmatter = agent.read_text(encoding="utf-8").split("---")[1]
            self.assertNotRegex(frontmatter, r"(?m)^effort\s*:", agent.name)


@unittest.skipUnless(os.environ.get("DEVFLOW_SMOKE") == "1",
                     "set DEVFLOW_SMOKE=1 to run real-CLI smoke tests (costs tokens)")
class BridgeSmokeTests(unittest.TestCase):
    """Exercise the real CLIs.

    The mocked tests above pin our own contract but cannot catch provider CLI
    drift — flag renames, output-envelope changes, or stdin handling. Opt-in
    because each case spends real tokens. The claude case needs this checkout, or a
    parent folder, trusted in your own ~/.claude.json.
    """

    # Must be real, verifiable work. An earlier version asked the peer to report a
    # canned success; a capable model correctly refused to fabricate one, so the
    # test measured compliance rather than the bridge.
    PROMPT = ("Check whether a README.md file exists at the root of this repository. "
              "Return status COMPLETED, summary stating what you found, artifacts "
              "listing README.md if it is present, an empty completed array, and "
              "null checkpoint and error.")

    def bridge(self, provider, host, timeout=300):
        import shutil
        if shutil.which(provider) is None:
            self.skipTest(f"{provider} CLI is not installed")
        with tempfile.TemporaryDirectory() as temp:
            prompt = Path(temp) / "prompt.md"
            prompt.write_text(self.PROMPT, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(BRIDGE), "--host", host, "--provider", provider,
                 "--role", "reviewer", "--repo", str(ROOT),
                 "--prompt-file", str(prompt), "--timeout", str(timeout)],
                text=True, capture_output=True, timeout=timeout + 60,
                # Deliberately an open pipe: a bridge that leaks stdin hangs here.
                input="",
            )

    def assert_valid(self, run):
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)
        value = MODULE.validate_result(json.loads(run.stdout))
        self.assertIsNotNone(value, f"schema drift: {run.stdout}")
        self.assertEqual("COMPLETED", value["status"])

    def test_real_codex_peer(self):
        self.assert_valid(self.bridge("codex", "claude"))

    def test_real_claude_peer(self):
        self.assert_valid(self.bridge("claude", "codex"))


if __name__ == "__main__":
    unittest.main()
