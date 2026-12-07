"""Over-planning cuts (quick 024). The routing is prompt text, so it is pinned as text.

protects: user-visible behaviour - /flow-plan, plan-checker, /flow-execute and /flow-verify routing (prompt contract).
"""
import unittest
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "plugins/devflow"
CUTS = [  # (file, phrases it must carry, phrases it must not carry)
    ("skills/flow-plan/SKILL.md",
     ["**Small work skips planner and checker** (every mode, `--gaps` included)",
      "with no new decision, no open `[NEEDS CLARIFICATION]` marker and nothing touching security, auth, secrets, money or PII",
      "its mini-plan written into the phase dir as the next `NN-MM-PLAN.md` and linted as in step 4",
      "`human_needed` stops with `/flow-execute` step 4's GATE",
      "and stop: steps 2–6 do not run", "without a SUMMARY is re-scanned",
      "Max 2 checker spawns in every tier", "an untagged issue counts as `[blocking]`",
      "the tags decide, never the `PASS` line",
      "max 2 rounds total", "not `--gaps`, and no plan in any phase lacks a SUMMARY → set it once by `/flow-new` step 2a"],
     ["Max 3 iterations", "max 3 rounds", "`[nit]`", "offer `/flow-quick` instead", "ROADMAP row done",
      "on pass set the ROADMAP row `verified`"]),
    ("agents/flow-plan-checker.md",
     ["plans with a SUMMARY are frozen history", "[blocking|security]", "`[blocking]`: a numbered check above fails",
      "nothing a compiler, the plan lint or the executor will catch"], ["[nit]"]),
    ("references/plan-format.md", ["max 2 checker spawns"], ["max 3 iterations"]),
    ("agents/flow-verifier.md", ["that a later decision supersedes is not a GAP (verification.md)"], []),
    ("references/verification.md",
     ["predates a later decision (DECISIONS.md, STATE.md Decisions, CONTEXT.md) is not a GAP",
      "Its must_haves stay frozen"], []),
    ("skills/flow-execute/SKILL.md",
     ["doc-only gap → /flow-quick", "A phase gets one `--gaps` plan wave", "likelihood × severity < 5",
      "never `[REPEAT]`", "out of VERIFICATION.md's `gaps:`",
      "note the old file's `status:` first", "when the noted old status was `gaps`"], []),
    ("skills/flow-verify/SKILL.md", ["`/flow-execute` step 4's cutoff, one-wave cap and `[REPEAT]` GATE", "(note its `status:` first)",
      "(`GATE` when capped or `[REPEAT]`)"], []),
    ("agents/flow-planner.md",
     ["target ≤12 KB per plan", "never trim a finished plan", "run the test suite to time it"],
     ["Prefer fewer, larger plans"]),
    ("skills/flow-next/SKILL.md", ["(its pre-flight may set a missing `tier`)"], ["No `tier` in `.planning/config.json`"]),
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
