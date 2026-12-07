"""Tests for the explicit-only rules, skill-description budget and model-tier pin in
scripts/validate-plugin.py. protects: external contract (Claude Code drops skill descriptions
over its listing budget; each agent's model tier is pinned in one table) and regression — an
unquoted ': ' in the flow-audit/flow-security-audit descriptions failed strict YAML (Codex).

Runs the real validator as CI does (subprocess, exit code, printed errors) against a temp
copy of the parts of this repo it reads, so a mutation never touches the working tree.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COPIED = ("scripts", "plugins", ".claude-plugin", ".agents")
FLAG = "disable-model-invocation: true\n"


class ExplicitOnlySkillsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        for name in COPIED:
            shutil.copytree(ROOT / name, self.tmp / name)

    def skill(self, name):
        return self.tmp / "plugins/devflow/skills" / name / "SKILL.md"

    def run_validator(self):
        return subprocess.run(
            [sys.executable, str(self.tmp / "scripts/validate-plugin.py")],
            capture_output=True, text=True, env=dict(os.environ))

    def test_unmodified_tree_passes(self):
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Plugin OK", result.stdout)

    def test_flag_removed_from_explicit_only_skill_fails(self):
        path = self.skill("flow-release")
        text = path.read_text(encoding="utf-8")
        self.assertIn(FLAG, text)
        path.write_text(text.replace(FLAG, ""), encoding="utf-8")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("flow-release/SKILL.md: explicit-only skill must set "
                      "disable-model-invocation: true", result.stdout)

    def test_flag_added_to_chained_skill_fails(self):
        path = self.skill("flow-pr")
        text = path.read_text(encoding="utf-8")
        self.assertNotIn("disable-model-invocation", text)
        head, sep, rest = text.partition("\n---")
        path.write_text(head + "\n" + FLAG.rstrip("\n") + sep + rest, encoding="utf-8")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("flow-pr/SKILL.md: /flow-next chains to this skill, so it must stay "
                      "model-invocable", result.stdout)

    def test_committed_version_fails(self):
        for rel, anchor in (("plugins/devflow/.claude-plugin/plugin.json", '"name": "devflow",'),
                            ("plugins/devflow/.codex-plugin/plugin.json", '"name": "devflow",'),
                            (".claude-plugin/marketplace.json", '"source": "./plugins/devflow",')):
            with self.subTest(rel):
                path = self.tmp / rel
                original = path.read_text(encoding="utf-8")
                self.assertIn(anchor, original)
                path.write_text(original.replace(anchor, anchor + ' "version": "1.0.0",'),
                                encoding="utf-8")
                result = self.run_validator()
                path.write_text(original, encoding="utf-8")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("remove `version`", result.stdout)

    def test_unquoted_colon_in_frontmatter_fails(self):
        # Codex parses frontmatter as strict YAML: an unquoted ": " drops the skill there.
        path = self.skill("flow-quick")
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("Args - task description", "Args: task description", 1),
                        encoding="utf-8")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("flow-quick/SKILL.md: frontmatter `description` is not a plain YAML scalar",
                      result.stdout)

    def test_over_length_description_fails(self):
        path = self.skill("flow-quick")
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"^description:.*$", "description: " + "x" * 301, text,
                       count=1, flags=re.M)
        path.write_text(text, encoding="utf-8")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("flow-quick/SKILL.md: description is 301 chars, max 300", result.stdout)

    def test_description_total_over_budget_fails(self):
        for path in (self.tmp / "plugins/devflow/skills").glob("*/SKILL.md"):
            text = path.read_text(encoding="utf-8")
            text = re.sub(r"^description:.*$", "description: " + "x" * 240, text,
                          count=1, flags=re.M)
            path.write_text(text, encoding="utf-8")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("skill descriptions total 6240 chars, max 6000", result.stdout)

    def test_model_tier_change_fails(self):
        path = self.tmp / "plugins/devflow/agents/flow-plan-checker.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("model: opus", text)
        path.write_text(text.replace("model: opus", "model: sonnet", 1), encoding="utf-8")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("flow-plan-checker.md: model must be opus (MODEL_TIERS)", result.stdout)


if __name__ == "__main__":
    unittest.main()
