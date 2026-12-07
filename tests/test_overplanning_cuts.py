"""Over-planning cuts (quick 024). The routing is prompt text, so it is pinned as text."""
import unittest
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "plugins/devflow"
CUTS = [  # (file, phrases it must carry, phrases it must not carry)
    ("skills/flow-plan/SKILL.md",
     ["**Small work skips planner and checker** (every mode, `--gaps` included)",
      "with no SUMMARY.md is re-scanned", "Max 2 checker spawns in every tier",
      "the tags decide, never the `PASS` line", "max 2 rounds total",
      "no `tier` → choose it once by `/flow-new` step 2a", "`chore(flow): plan phase NN gaps`"],
     ["Max 3 iterations", "max 3 rounds", "`[nit]`", "offer `/flow-quick` instead"]),
    ("agents/flow-plan-checker.md",
     ["plans with a SUMMARY are frozen history", "[blocking|security]",
      "do not report what a compiler, the plan lint or the executor will catch"], ["[nit]"]),
    ("references/plan-format.md", ["max 2 checker spawns"], ["max 3 iterations"]),
    ("agents/flow-verifier.md", ["predates a later decision is not a GAP"], []),
    ("references/verification.md", ["predates a later decision is not a GAP"], []),
    ("skills/flow-execute/SKILL.md",
     ["doc-only gap → /flow-quick", "one `--gaps` plan wave", "likelihood × severity < 5"], []),
    ("agents/flow-planner.md",
     ["target ≤12 KB per plan", "do not run the test suite to time it"], ["Prefer fewer, larger plans"]),
    ("skills/flow-next/SKILL.md", ["No `tier` in `.planning/config.json`"], []),
]


class OverplanningCuts(unittest.TestCase):
    def test_each_cut_is_wired(self):
        for rel, present, absent in CUTS:
            text = (P / rel).read_text(encoding="utf-8")
            for phrase in present + absent:
                with self.subTest(file=rel, phrase=phrase):
                    self.assertEqual(phrase in text, phrase in present, f"{rel}: {phrase}")

    def test_plan_size_target_is_advisory_never_a_lint_gate(self):
        lint = (P / "scripts/flow-plan-lint.py").read_text(encoding="utf-8")
        self.assertIn("LITE_MAX_BYTES = 16384", lint)
        for size_rule in ("12288", "12 KB", "12KB", "12 * 1024"):
            self.assertNotIn(size_rule, lint)


if __name__ == "__main__":
    unittest.main()
