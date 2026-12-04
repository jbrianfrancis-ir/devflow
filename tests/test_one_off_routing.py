"""One-off job routing (/flow-new). The routing is prompt text, so it is checked as text."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/devflow"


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


if __name__ == "__main__":
    unittest.main()
