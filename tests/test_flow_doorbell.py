"""Tests for the doorbell sender: flow-doorbell.py, run as a real subprocess.

protects: a user-visible behaviour through a real entry point (the sender CLI an opted-in
user's /flow-pr and /flow-ci invoke) and a secret — a webhook URL or sender key must never
reach the log, stdout or stderr. Every config value here is a distinctive SYNTHETIC marker
(KEYMARK-.../URLMARK-...); none of it is a real webhook or key.
"""
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins/devflow/scripts/flow-doorbell.py"
SKILLS = ROOT / "plugins/devflow/skills"

REPO = "jbrianfrancis-ir/SpecialProjects.Demo"
SHA = "a" * 40
KEY = "KEYMARK-doorbell-test-9c1d2e"
URL_PATH = "/hook/URLMARK-7f3e"


class Stub:
    """A local HTTP server that records every request and answers with a settable status."""

    def __init__(self):
        requests = self.requests = []
        state = {"status": 200}
        self.state = state

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length)
                try:
                    parsed = json.loads(body)
                except json.JSONDecodeError:
                    parsed = None
                requests.append((self.path, dict(self.headers), parsed))
                self.send_response(state["status"])
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def port(self):
        return self.server.server_address[1]

    def set_status(self, code):
        self.state["status"] = code

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


class Home:
    """A fixture $HOME with ~/.config/grok-doorbell/{url,sender-key} pointed at a stub."""

    def __init__(self, port, url_mode=0o644, key_mode=0o600, dir_mode=0o700):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)
        conf = self.path / ".config/grok-doorbell"
        conf.mkdir(parents=True)
        conf.chmod(dir_mode)
        (conf / "url").write_text(f"http://127.0.0.1:{port}{URL_PATH}\n", encoding="utf-8")
        (conf / "url").chmod(url_mode)
        (conf / "sender-key").write_text(KEY, encoding="utf-8")
        (conf / "sender-key").chmod(key_mode)

    def log_lines(self):
        log = self.path / ".local/state/grok-doorbell/doorbell.jsonl"
        if not log.is_file():
            return []
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()
                if line.strip()]

    def log_text(self):
        log = self.path / ".local/state/grok-doorbell/doorbell.jsonl"
        return log.read_text(encoding="utf-8") if log.is_file() else ""

    def cleanup(self):
        self.temp.cleanup()


def run(home, *args, now=None, extra_env=None):
    env = {k: v for k, v in os.environ.items()
            if not k.endswith("_proxy") and not k.endswith("_PROXY")}
    env["HOME"] = str(home.path)
    env["USERPROFILE"] = str(home.path)  # Path.home() on Windows: never the real home
    if now is not None:
        env["DOORBELL_NOW"] = now
    env.update(extra_env or {})
    return subprocess.run([sys.executable, str(SCRIPT), *args], text=True,
                          capture_output=True, env=env)


class DoorbellTest(unittest.TestCase):
    def setUp(self):
        self.stub = Stub()
        self.addCleanup(self.stub.stop)
        self.home = Home(self.stub.port)
        self.addCleanup(self.home.cleanup)

    def test_ci_green_sent_once_with_exact_payload_and_log(self):
        result = run(self.home, "ci_green", REPO, "7", SHA, now="2026-12-13T12:00:00-05:00")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(1, len(result.stdout.splitlines()))
        self.assertEqual(1, len(self.stub.requests))
        path, headers, body = self.stub.requests[0]
        self.assertEqual(URL_PATH, path)
        self.assertEqual(f"Bearer {KEY}", headers.get("Authorization"))
        self.assertEqual(
            {"v", "kind", "repo", "pr", "pr_url", "head_sha", "idem", "hop", "sent_at"},
            set(body))
        self.assertEqual(1, body["v"])
        self.assertEqual(1, body["hop"])
        self.assertEqual("ci_green", body["kind"])
        self.assertEqual(REPO, body["repo"])
        self.assertEqual(7, body["pr"])
        self.assertIsInstance(body["pr"], int)
        self.assertEqual(f"https://github.com/{REPO}/pull/7", body["pr_url"])
        self.assertEqual(SHA, body["head_sha"])
        self.assertEqual(f"{REPO}#7@{SHA}:ci_green", body["idem"])
        self.assertRegex(body["sent_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d-0[45]:00$")
        self.assertTrue(body["sent_at"].endswith("-05:00"))

        lines = self.home.log_lines()
        self.assertEqual(1, len(lines))
        entry = lines[0]
        self.assertEqual(
            {"ts", "side", "decision", "reason", "kind", "repo", "pr", "head_sha", "idem",
             "day_count", "pr_count", "http"}, set(entry))
        self.assertEqual("sender", entry["side"])
        self.assertEqual("sent", entry["decision"])
        self.assertEqual(1, entry["day_count"])
        self.assertEqual(1, entry["pr_count"])
        self.assertEqual(200, entry["http"])

    def test_sent_at_offset_follows_dst(self):
        result = run(self.home, "ci_green", REPO, "7", SHA, now="2026-07-01T12:00:00-04:00")
        self.assertEqual(0, result.returncode, result.stderr)
        body = self.stub.requests[0][2]
        self.assertTrue(body["sent_at"].endswith("-04:00"), body["sent_at"])

    def test_real_clock_sends_with_an_et_offset_and_counts_the_day(self):
        # Production never sets DOORBELL_NOW; a naive clock would break sent_at and the day cap.
        run(self.home, "ci_green", REPO, "7", SHA)
        run(self.home, "ci_green", REPO, "8", SHA)
        self.assertEqual(2, len(self.stub.requests))
        self.assertRegex(self.stub.requests[0][2]["sent_at"], r"-0[45]:00$")
        self.assertEqual(2, self.home.log_lines()[-1]["day_count"])

    @unittest.skipIf(importlib.util.find_spec("tzdata") is not None,
                     "zoneinfo falls back to the tzdata package, so the tz-failure path never runs")
    def test_missing_tz_database_still_exits_zero(self):
        # r1 review: ZoneInfo at import time crashed with a traceback and exit 1.
        result = run(self.home, "ci_green", REPO, "7", SHA,
                     extra_env={"PYTHONTZPATH": "/nonexistent-tz"})
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("doorbell: internal error", result.stdout.strip())
        self.assertEqual([], self.stub.requests)
        self.assertNotIn("Traceback", result.stderr)

    def test_loopback_url_bypasses_proxy_settings(self):
        # r1 review: a plain-http bearer header must never go to a *_proxy host.
        dead = {"http_proxy": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9",
                "no_proxy": "", "NO_PROXY": ""}
        run(self.home, "ci_green", REPO, "7", SHA, extra_env=dead)
        self.assertEqual(1, len(self.stub.requests))
        self.assertEqual("sent", self.home.log_lines()[-1]["decision"])

    def test_malformed_state_lines_are_skipped(self):
        # r1 review: a non-UTF-8 line or a list idem turned every later run into internal error.
        state = self.home.path / ".local/state/grok-doorbell"
        state.mkdir(parents=True)
        (state / "doorbell.jsonl").write_bytes(
            b'\xff\xfe not utf-8\n{"side": "sender", "decision": "sent", "idem": ["x"]}\n[1]\n')
        result = run(self.home, "ci_green", REPO, "7", SHA)
        self.assertEqual("doorbell: ci_green sent", result.stdout.strip())
        self.assertEqual(1, len(self.stub.requests))

    def test_pr_cap_holds_for_a_long_repo_name(self):
        # r1 review: the logged repo was cut to 100 chars, so the per-PR cap never matched.
        long_repo = "jbrianfrancis-ir/SpecialProjects." + "x" * 90
        for n in range(4):
            run(self.home, "ci_green", long_repo, "7", f"{n:x}" * 40,
                now="2026-12-13T09:00:00-05:00")
        self.assertEqual(3, len(self.stub.requests))
        self.assertEqual("capped", self.home.log_lines()[-1]["decision"])

    def test_dedup_second_call_is_dup_and_posts_once(self):
        run(self.home, "ci_green", REPO, "7", SHA, now="2026-12-13T12:00:00-05:00")
        second = run(self.home, "ci_green", REPO, "7", SHA, now="2026-12-13T12:05:00-05:00")
        self.assertEqual(0, second.returncode)
        self.assertEqual(1, len(self.stub.requests))
        lines = self.home.log_lines()
        self.assertEqual(2, len(lines))
        self.assertEqual("dup", lines[1]["decision"])
        self.assertEqual("already sent", lines[1]["reason"])

    def test_day_cap_ten_then_eleventh_capped(self):
        for n in range(10):
            result = run(self.home, "ci_green", REPO, str(n + 1), "a" * 39 + "b",
                        now="2026-12-13T09:00:00-05:00")
            self.assertEqual(0, result.returncode)
        self.assertEqual(10, len(self.stub.requests))
        eleventh = run(self.home, "ci_green", REPO, "11", "c" * 40,
                      now="2026-12-13T09:30:00-05:00")
        self.assertEqual(0, eleventh.returncode)
        self.assertEqual(10, len(self.stub.requests))
        lines = self.home.log_lines()
        self.assertEqual("capped", lines[-1]["decision"])
        self.assertEqual("day cap 10", lines[-1]["reason"])

    def test_pr_cap_three_per_pr_then_fourth_capped(self):
        shas = [chr(ord("a") + i) * 40 for i in range(4)]
        for sha in shas[:3]:
            result = run(self.home, "ci_green", REPO, "9", sha, now="2026-12-13T09:00:00-05:00")
            self.assertEqual(0, result.returncode)
        self.assertEqual(3, len(self.stub.requests))
        fourth = run(self.home, "ci_green", REPO, "9", shas[3], now="2026-12-13T09:05:00-05:00")
        self.assertEqual(0, fourth.returncode)
        self.assertEqual(3, len(self.stub.requests))
        lines = self.home.log_lines()
        self.assertEqual("capped", lines[-1]["decision"])
        self.assertEqual("pr cap 3", lines[-1]["reason"])

    def test_day_reset_on_new_et_day(self):
        for n in range(10):
            run(self.home, "ci_green", REPO, str(n + 1), "a" * 39 + "b",
                now="2026-12-13T09:00:00-05:00")
        self.assertEqual(10, len(self.stub.requests))
        next_day = run(self.home, "ci_green", REPO, "20", "d" * 40,
                       now="2026-12-14T09:00:00-05:00")
        self.assertEqual(0, next_day.returncode)
        self.assertEqual(11, len(self.stub.requests))
        last = self.home.log_lines()[-1]
        self.assertEqual("sent", last["decision"])
        self.assertEqual(1, last["day_count"])

    def test_utc_offset_still_resolves_to_same_et_day(self):
        for n in range(10):
            run(self.home, "ci_green", REPO, str(n + 1), "a" * 39 + "b",
                now="2026-12-13T09:00:00-05:00")
        self.assertEqual(10, len(self.stub.requests))
        still_same_day = run(self.home, "ci_green", REPO, "30", "e" * 40,
                             now="2026-12-14T03:00:00+00:00")
        self.assertEqual(0, still_same_day.returncode)
        self.assertEqual(10, len(self.stub.requests))
        self.assertEqual("capped", self.home.log_lines()[-1]["decision"])

    def test_pr_ready_never_capped_and_does_not_count_toward_day_cap(self):
        for n in range(12):
            result = run(self.home, "pr_ready", REPO, str(n + 1), "a" * 39 + "b",
                        now="2026-12-13T09:00:00-05:00")
            self.assertEqual(0, result.returncode)
        self.assertEqual(12, len(self.stub.requests))
        for line in self.home.log_lines():
            self.assertEqual("sent", line["decision"])
        green = run(self.home, "ci_green", REPO, "1", "f" * 40, now="2026-12-13T09:30:00-05:00")
        self.assertEqual(0, green.returncode)
        self.assertEqual(13, len(self.stub.requests))
        last = self.home.log_lines()[-1]
        self.assertEqual("sent", last["decision"])
        self.assertEqual(1, last["day_count"])
        self.assertEqual(1, last["pr_count"])  # PR 1's pr_ready does not count either

    def test_rejected_inputs_are_rejected_with_no_request_and_exit_zero(self):
        cases = [
            ("ci_green", "someone-else/SpecialProjects.Demo", "7", SHA),
            ("ci_green", "jbrianfrancis-ir/devflow", "7", SHA),
            ("ci_green", REPO, "7", SHA[:39]),
            ("ci_green", REPO, "7", SHA.upper()),
            ("ci_green", REPO, "7", "z" * 40),
            ("ci_blue", REPO, "7", SHA),
            ("ci_green", REPO, "abc", SHA),
            ("ci_green", REPO, "0", SHA),
        ]
        for args in cases:
            result = run(self.home, *args, now="2026-12-13T09:00:00-05:00")
            self.assertEqual(0, result.returncode, args)
            self.assertEqual([], self.stub.requests, args)
            self.assertEqual("rejected", self.home.log_lines()[-1]["decision"], args)

    def test_wrong_arg_count_is_rejected(self):
        result = run(self.home, "ci_green", REPO, "7")
        self.assertEqual(0, result.returncode)
        self.assertEqual([], self.stub.requests)
        self.assertEqual("rejected", self.home.log_lines()[-1]["decision"])

    def test_ci_red_is_filed_not_sent(self):
        result = run(self.home, "ci_red", REPO, "7", SHA, now="2026-12-13T09:00:00-05:00")
        self.assertEqual(0, result.returncode)
        self.assertEqual([], self.stub.requests)
        self.assertEqual("filed", self.home.log_lines()[-1]["decision"])

    def test_not_configured_when_url_missing(self):
        (self.home.path / ".config/grok-doorbell/url").unlink()
        result = run(self.home, "ci_green", REPO, "7", SHA)
        self.assertEqual(0, result.returncode)
        self.assertEqual("", result.stderr)
        self.assertEqual([], self.stub.requests)
        entry = self.home.log_lines()[-1]
        self.assertEqual("error", entry["decision"])
        self.assertEqual("not configured", entry["reason"])

    def test_not_configured_when_sender_key_missing(self):
        (self.home.path / ".config/grok-doorbell/sender-key").unlink()
        result = run(self.home, "ci_green", REPO, "7", SHA)
        self.assertEqual(0, result.returncode)
        self.assertEqual("", result.stderr)
        self.assertEqual([], self.stub.requests)
        entry = self.home.log_lines()[-1]
        self.assertEqual("error", entry["decision"])
        self.assertEqual("not configured", entry["reason"])

    @unittest.skipUnless(os.name == "posix", "posix permission bits only")
    def test_loose_key_permissions_block_send(self):
        (self.home.path / ".config/grok-doorbell/sender-key").chmod(0o644)
        result = run(self.home, "ci_green", REPO, "7", SHA)
        self.assertEqual(0, result.returncode)
        self.assertEqual([], self.stub.requests)
        self.assertNotEqual("", result.stderr)
        entry = self.home.log_lines()[-1]
        self.assertEqual("error", entry["decision"])
        self.assertEqual("config permissions too loose", entry["reason"])

    @unittest.skipUnless(os.name == "posix", "posix permission bits only")
    def test_group_writable_url_blocks_send(self):
        # r1 review: a group-writable url (which picks where the key goes) was accepted.
        (self.home.path / ".config/grok-doorbell/url").chmod(0o664)
        run(self.home, "ci_green", REPO, "7", SHA)
        self.assertEqual([], self.stub.requests)
        self.assertEqual("config permissions too loose", self.home.log_lines()[-1]["reason"])

    @unittest.skipUnless(os.name == "posix", "posix permission bits only")
    def test_loose_dir_permissions_block_send(self):
        (self.home.path / ".config/grok-doorbell").chmod(0o755)
        result = run(self.home, "ci_green", REPO, "7", SHA)
        self.assertEqual(0, result.returncode)
        self.assertEqual([], self.stub.requests)
        self.assertNotEqual("", result.stderr)
        entry = self.home.log_lines()[-1]
        self.assertEqual("error", entry["decision"])
        self.assertEqual("config permissions too loose", entry["reason"])

    def test_stub_500_errors_and_records_nothing_then_rerun_sends(self):
        self.stub.set_status(500)
        first = run(self.home, "ci_green", REPO, "7", SHA, now="2026-12-13T09:00:00-05:00")
        self.assertEqual(0, first.returncode)
        entry = self.home.log_lines()[-1]
        self.assertEqual("error", entry["decision"])
        self.assertEqual(500, entry["http"])
        self.stub.set_status(200)
        second = run(self.home, "ci_green", REPO, "7", SHA, now="2026-12-13T09:05:00-05:00")
        self.assertEqual(0, second.returncode)
        self.assertEqual(2, len(self.stub.requests))  # 1 failed attempt + 1 that sent
        self.assertEqual("sent", self.home.log_lines()[-1]["decision"])

    def test_secrets_never_leak_to_log_stdout_or_stderr(self):
        outputs = []
        outputs.append(run(self.home, "ci_green", REPO, "1", "1" * 40,
                          now="2026-12-13T09:00:00-05:00"))
        outputs.append(run(self.home, "ci_green", REPO, "1", "1" * 40,
                          now="2026-12-13T09:05:00-05:00"))
        (self.home.path / ".config/grok-doorbell/url").unlink()
        outputs.append(run(self.home, "ci_green", REPO, "2", "2" * 40))
        (self.home.path / ".config/grok-doorbell/url").write_text(
            f"http://127.0.0.1:{self.stub.port}{URL_PATH}\n", encoding="utf-8")
        (self.home.path / ".config/grok-doorbell/sender-key").chmod(0o644)
        outputs.append(run(self.home, "ci_green", REPO, "3", "3" * 40))
        (self.home.path / ".config/grok-doorbell/sender-key").chmod(0o600)
        self.stub.set_status(500)
        outputs.append(run(self.home, "ci_green", REPO, "4", "4" * 40,
                          now="2026-12-13T09:10:00-05:00"))
        # The paths really ran (a silent no-op sender would leak nothing too).
        self.assertEqual([r["decision"] for r in self.home.log_lines()],
                         ["sent", "dup", "error", "error", "error"])
        for value in (KEY, "URLMARK", f"127.0.0.1:{self.stub.port}"):
            self.assertNotIn(value, self.home.log_text())
            for result in outputs:
                self.assertNotIn(value, result.stdout)
                self.assertNotIn(value, result.stderr)

    def test_skills_are_wired_to_the_sender(self):
        flow_pr = (SKILLS / "flow-pr/SKILL.md").read_text(encoding="utf-8")
        flow_ci = (SKILLS / "flow-ci/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("flow-doorbell.py pr_ready", flow_pr)
        self.assertIn("flow-doorbell.py ci_green", flow_pr)
        self.assertIn("flow-doorbell.py ci_green", flow_ci)
        # r1 class "undefined ci/local-ci.sh pass condition": both sites define it the same way.
        # r2 class "empty statusCheckRollup read as CI off": CI-off comes from the workflows.
        for text in (flow_pr, flow_ci):
            self.assertIn("an empty rollup alone is never green", text)
            # r3 class "CI-off inferred from pull_request trigger only": push too, exit 1 only,
            # and a red or pending rollup still vetoes.
            self.assertIn("git grep -l -e pull_request -e push", text)
            self.assertIn("exits 1; exit 0 or any error is not off", text)
            self.assertIn("no failing or pending check", text)
        self.assertIn("this pass pushed nothing, take the last step-1 read", flow_ci)


if __name__ == "__main__":
    unittest.main()
