"""protects: external contract - the prompt each spawned DevFlow role (planner, plan-checker,
verifier, executor) and each in-session fixer receives must carry test-policy.md; a dropped
path silently restores test bloat. Rows slice the spawn or read line itself, not the whole file.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/devflow"


def read(rel):
    return (PLUGIN / rel).read_text(encoding="utf-8")


def between(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


def to_next(text, start, sep):
    i = text.index(start)
    j = text.find(sep, i)
    return text[i:] if j == -1 else text[i:j]


def window(text, start, width):
    i = text.index(start)
    para = text.find("\n\n", i)
    end = i + width if para == -1 else min(i + width, para)
    return text[i:end]


ROWS = [
    ("flow-plan planner prompt", "skills/flow-plan/SKILL.md",
     lambda t: between(t, "3. **Plan**", "4. **Check**")),
    ("flow-plan checker prompt", "skills/flow-plan/SKILL.md",
     lambda t: between(t, "4. **Check**", "4b.")),
    ("flow-verify verifier prompt", "skills/flow-verify/SKILL.md",
     lambda t: to_next(t, "1. Spawn `flow-verifier`", "\n")),
    ("flow-pr fix step", "skills/flow-pr/SKILL.md", lambda t: window(t, "Fixes commit as", 600)),
    ("flow-ci fix step", "skills/flow-ci/SKILL.md",
     lambda t: to_next(t, "**Caused by this branch**", "\n")),
    ("flow-harden audit", "skills/flow-harden/SKILL.md",
     lambda t: to_next(t, "3. **Audit**", "\n\n")),
    ("flow-harden fix spawns", "skills/flow-harden/SKILL.md",
     lambda t: to_next(t, "4. **Fix**", "\n")),
    ("flow-execute executor prompt", "skills/flow-execute/SKILL.md",
     lambda t: to_next(t, "2. Spawn every executor", "\n")),
    ("flow-execute verifier prompt", "skills/flow-execute/SKILL.md",
     lambda t: to_next(t, "4. **Verify**", "\n")),
    ("flow-quick executor prompt", "skills/flow-quick/SKILL.md",
     lambda t: to_next(t, "- **Non-trivial**", "\n")),
    ("flow-planner agent", "agents/flow-planner.md",
     lambda t: to_next(t, "First read the plan-format", "\n")),
    ("flow-plan-checker agent", "agents/flow-plan-checker.md",
     lambda t: to_next(t, "Read the plan-format", "\n")),
    ("flow-verifier agent", "agents/flow-verifier.md",
     lambda t: to_next(t, "Read the verification reference", "\n")),
]


class TestPolicyWiring(unittest.TestCase):
    def test_every_spawn_fix_site_names_test_policy(self):
        for label, rel, slicer in ROWS:
            with self.subTest(label=label, file=rel):
                self.assertIn("test-policy.md", slicer(read(rel)),
                              f"{rel} lost its test-policy.md reference — add the path "
                              f"back to the prompt ({label})")


if __name__ == "__main__":
    unittest.main()
