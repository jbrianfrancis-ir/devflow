"""Over-planning cuts (quick 024). The routing is prompt text, so it is pinned as text.

protects: user-visible behaviour - /flow-plan, plan-checker, /flow-execute and /flow-verify routing (prompt contract).
"""
import unittest
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "plugins/devflow"
CUTS = [  # (file, phrases it must carry, phrases it must not carry)
    ("skills/flow-plan/SKILL.md",
     ["**Small work skips planner and checker** (every mode, `--gaps` included)",
      "no new decision and no open `[NEEDS CLARIFICATION]` marker",
      "on pass set the ROADMAP row `verified`", "without a SUMMARY is re-scanned",
      "Max 2 checker spawns in every tier", "an untagged issue counts as `[blocking]`",
      "max 2 rounds total", "no `tier` and no plan lacks a SUMMARY → set it once by `/flow-new` step 2a"],
     ["Max 3 iterations", "max 3 rounds", "`[nit]`", "offer `/flow-quick` instead", "ROADMAP row done"]),
    ("agents/flow-plan-checker.md",
     ["plans with a SUMMARY are frozen history", "[blocking|security]", "`[blocking]`: a numbered check above fails",
      "nothing a compiler, the plan lint or the executor will catch"], ["[nit]"]),
    ("references/plan-format.md", ["max 2 checker spawns"], ["max 3 iterations"]),
    ("agents/flow-verifier.md", ["Executed plans are frozen history (verification.md)"], []),
    ("references/verification.md",
     ["predates a later decision (DECISIONS.md, STATE.md Decisions, CONTEXT.md) is not a GAP",
      "Its must_haves stay frozen"], []),
    ("skills/flow-execute/SKILL.md",
     ["doc-only gap → /flow-quick", "A phase gets one `--gaps` plan wave", "likelihood × severity < 5",
      "never `[REPEAT]`", "out of VERIFICATION.md's `gaps:`",
      "the VERIFICATION.md just replaced already had `status: gaps`"], []),
    ("skills/flow-verify/SKILL.md", ["`/flow-execute` step 4's cutoff and one-wave cap"], []),
    ("agents/flow-planner.md",
     ["target ≤12 KB per plan", "never trim a finished plan", "run the test suite to time it"],
     ["Prefer fewer, larger plans"]),
    ("skills/flow-next/SKILL.md", ["(its pre-flight sets a missing `tier`)"], []),
]


class OverplanningCuts(unittest.TestCase):
    def test_each_cut_is_wired(self):
        for rel, present, absent in CUTS:
            text = (P / rel).read_text(encoding="utf-8")
            for phrase in present + absent:
                with self.subTest(file=rel, phrase=phrase):
                    self.assertEqual(phrase in text, phrase in present, f"{rel}: {phrase}")


if __name__ == "__main__":
    unittest.main()
