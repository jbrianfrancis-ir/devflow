"""One-off job routing (/flow-new) and the plan-count guard (flow-plan-lint.py).

The routing is prompt text, so it is checked as text. The guard is deterministic, so it is
run as the real CLI against throwaway phase trees under the system temp dir: it must inform
(exit 0) past 20 plans, or past 4 phases on a lite/one-off job, and stay quiet at 20 / 4.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_flow_plan_lint import git, plan  # noqa: E402  (same fixture shape as the lint tests)

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/devflow"
SCRIPT = PLUGIN / "scripts/flow-plan-lint.py"
INFO = ("INFO plan-count: {plans} plans across {phases} phases (guard: >20 plans, or >4 phases "
        "on a lite/one-off job). Information only - planning continues; nothing to stop or "
        "collapse.")


def read(rel):
    return (PLUGIN / rel).read_text(encoding="utf-8")


class RoutingText(unittest.TestCase):
    def test_flow_new_routes_one_off_jobs_to_lite(self):
        text = read("skills/flow-new/SKILL.md")
        for signal in ("export", "dump", "CSV", "JSON export", "report", "format", "convert",
                       "one-off/one-time script", "backfill"):
            self.assertIn(signal, text)
        self.assertIn("**One-off jobs default to `lite` whatever the size**", text)
        self.assertIn("no long-lived service, no deploy target, and no UI", text)
        self.assertIn("A long-lived service (API, worker, daemon, web app, a scheduled pipeline "
                      "that keeps running) is not one-off", text)
        self.assertIn("Offer `/flow-quick` first", text)
        self.assertIn('`"one_off":true`', text)
        self.assertIn("One-off export/report job -> lite tier (say --tier full to opt in to the "
                      "full loop).", text)
        self.assertIn("never force full silently", text)

    def test_flow_plan_runs_the_guard_before_planning(self):
        text = read("skills/flow-plan/SKILL.md")
        step3 = text[text.index("3. **Plan**"):text.index("spawn `flow-planner`")]
        self.assertIn("--plan-count --adding", step3)
        self.assertIn("never blocks", step3)
        self.assertIn("never asks", step3)
        self.assertIn("log it to JOURNAL.md, and continue", step3)
        self.assertNotIn("offer to collapse", step3)

    def test_thresholds_live_only_in_the_script(self):
        self.assertIn("GUARD_MAX_PLANS = 20\nGUARD_MAX_SMALL_PHASES = 4\n",
                      SCRIPT.read_text(encoding="utf-8"))
        for rel in ("skills/flow-plan/SKILL.md", "skills/flow-new/SKILL.md",
                    "references/plan-format.md"):
            self.assertNotIn(">20", read(rel), rel)
            self.assertNotIn("20 plans", read(rel), rel)


class PlanCountGuard(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.repo = Path(self.tempdir.name) / "repo"
        (self.repo / "src").mkdir(parents=True)
        (self.repo / "src/a.py").write_text("a = 1\n")
        git(self.repo, "init", "-q")
        git(self.repo, "add", "-A")
        git(self.repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
            "commit", "-q", "-m", "base")
        self.phases = self.repo / ".planning/phases"

    def tearDown(self):
        self.tempdir.cleanup()

    def tree(self, per_phase, config=None):
        """per_phase: plan counts, one entry per phase dir. Returns the first phase dir."""
        for n, count in enumerate(per_phase, 1):
            d = self.phases / f"{n:02d}-p{n}"
            d.mkdir(parents=True)
            for m in range(1, count + 1):
                (d / f"{n:02d}-{m:02d}-PLAN.md").write_text(plan(f"{n:02d}-{m:02d}"))
        if config is not None:
            (self.repo / ".planning/config.json").write_text(json.dumps(config))
        return self.phases / "01-p1"

    def run_cli(self, phase_dir, *args):
        return subprocess.run([sys.executable, str(SCRIPT), str(phase_dir), *args],
                              cwd=self.repo, capture_output=True, text=True)

    def assert_informs(self, result, plans, phases):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(INFO.format(plans=plans, phases=phases), result.stdout)

    def assert_quiet(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("WARN", result.stdout)
        self.assertNotIn("INFO", result.stdout)

    def test_twenty_one_plans_inform(self):
        self.assert_informs(self.run_cli(self.tree([11, 10]), "--plan-count"), 21, 2)

    def test_twenty_plans_quiet(self):
        result = self.run_cli(self.tree([10, 10]), "--plan-count")
        self.assert_quiet(result)
        self.assertIn("plan-count: 20 plans across 2 phases (under the guard)", result.stdout)

    def test_plans_about_to_be_written_count(self):
        first = self.tree([10, 10])
        self.assert_informs(self.run_cli(self.phases / "03-p3", "--plan-count", "--adding", "1"),
                          21, 3)
        self.assert_quiet(self.run_cli(first, "--plan-count", "--adding", "0"))

    def test_lite_five_phases_inform(self):
        self.assert_informs(self.run_cli(self.tree([1, 1, 1, 1, 1], {"tier": "lite"}),
                                          "--plan-count"), 5, 5)

    def test_lite_four_phases_quiet(self):
        self.assert_quiet(self.run_cli(self.tree([1, 1, 1, 1], {"tier": "lite"}), "--plan-count"))

    def test_one_off_on_full_tier_five_phases_inform(self):
        config = {"tier": "full", "one_off": True}
        self.assert_informs(self.run_cli(self.tree([1, 1, 1, 1, 1], config), "--plan-count"), 5, 5)

    def test_full_tier_five_phases_quiet(self):
        self.assert_quiet(self.run_cli(self.tree([1, 1, 1, 1, 1], {"tier": "full"}),
                                        "--plan-count"))

    def test_regular_lint_prints_the_info_without_failing(self):
        first = self.tree([1, 10, 10])
        result = self.run_cli(first)
        self.assert_informs(result, 21, 3)
        self.assertIn("0 findings", result.stdout)
        data = json.loads(self.run_cli(first, "--json").stdout)
        self.assertEqual(data["findings"], [])
        self.assertEqual(data["plan_count"], INFO.format(plans=21, phases=3))


if __name__ == "__main__":
    unittest.main()
