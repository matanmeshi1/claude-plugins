"""Tests for scripts/cost.py. Run: python3 -m unittest discover -s plugins/matanmeshi/skills/to-pr/tests"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import cost  # noqa: E402

RUN = "2026-12-26_trial"
PRICES = cost.load_prices()


def assistant(ts: str, msg_id: str, model: str = "claude-opus-5-5", **usage) -> dict:
    return {"type": "assistant", "timestamp": ts, "message": {"id": msg_id, "model": model, "usage": usage}}


def marker_line(ts: str, run_id: str = RUN) -> dict:
    return {"type": "user", "timestamp": ts, "message": {"content": f"{cost.marker(run_id)} {ts}"}}


def write(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(e) + "\n" for e in entries) + '{"truncated', encoding="utf-8")


class MessageCost(unittest.TestCase):
    def usd(self, model="claude-opus-5-5", **usage):
        return cost.message_usd({"model": model, "usage": usage}, PRICES, cost.Totals())

    def test_prices_each_token_kind(self):
        usd = self.usd(
            input_tokens=1_000_000,
            cache_read_input_tokens=1_000_000,
            cache_creation_input_tokens=2_000_000,
            cache_creation={"ephemeral_1h_input_tokens": 1_000_000, "ephemeral_5m_input_tokens": 1_000_000},
            output_tokens=1_000_000,
        )
        self.assertAlmostEqual(usd, 4 + 0.2 + 8 + 5 + 20)

    def test_cache_writes_without_a_split_are_5m(self):
        self.assertAlmostEqual(self.usd(cache_creation_input_tokens=1_000_000), 5)

    def test_fast_mode_and_us_inference_multiply(self):
        self.assertAlmostEqual(self.usd(output_tokens=1_000_000, speed="fast"), 40)
        self.assertAlmostEqual(self.usd(output_tokens=1_000_000, inference_geo="us"), 22)

    def test_haiku_long_prompts_cost_more(self):
        short = self.usd("claude-haiku-5-5", input_tokens=100_000)
        long = self.usd("claude-haiku-5-5", input_tokens=100_001)
        self.assertAlmostEqual(short, 0.01)
        self.assertAlmostEqual(long, 100_001 * 0.5 / 1e6)

    def test_longest_prefix_wins(self):
        self.assertEqual(cost.rates_for("claude-opus-5-5-20261101", PRICES)["output"], 20)
        self.assertEqual(cost.rates_for("claude-opus-5-20260101", PRICES)["output"], 25)

    def test_unknown_models_use_the_fallback_and_are_flagged(self):
        totals = cost.Totals()
        usd = cost.message_usd({"model": "claude-new-9", "usage": {"output_tokens": 1_000_000}}, PRICES, totals)
        self.assertAlmostEqual(usd, 20)
        self.assertEqual(totals.unpriced_models, {"claude-new-9"})

    def test_synthetic_messages_cost_nothing(self):
        totals = cost.Totals()
        self.assertEqual(cost.message_usd({"model": "<synthetic>", "usage": {"input_tokens": 0}}, PRICES, totals), 0)
        self.assertEqual(totals.unpriced_models, set())

    def test_web_searches_are_billed(self):
        self.assertAlmostEqual(self.usd(server_tool_use={"web_search_requests": 3}), 0.03)


class RunReport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.projects = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def report(self, extra=0.0):
        return cost.build_report(RUN, self.projects, PRICES, extra)

    def test_counts_only_marked_sessions_from_the_marker_on(self):
        session = self.projects / "-repo" / "s1.jsonl"
        write(session, [
            assistant("2026-12-26T09:00:00Z", "before", output_tokens=1_000_000),
            marker_line("2026-12-26T10:00:00Z"),
            assistant("2026-12-26T10:01:00Z", "a", output_tokens=1_000_000),
            assistant("2026-12-26T10:01:00Z", "a", output_tokens=1_000_000),  # same response, another block
        ])
        write(self.projects / "-repo" / "other.jsonl", [assistant("2026-12-26T10:05:00Z", "x", output_tokens=10**6)])
        write(self.projects / "-repo" / "s2.jsonl", [marker_line("2026-12-26T10:00:00Z", "another-run")])

        report = self.report()
        self.assertEqual(report.sessions, 1)
        self.assertAlmostEqual(report.claude_usd, 20)

    def test_adds_subagents_started_after_the_marker(self):
        session = self.projects / "-repo" / "s1.jsonl"
        write(session, [marker_line("2026-12-26T10:00:00Z"), assistant("2026-12-26T10:01:00Z", "a")])
        agents = self.projects / "-repo" / "s1" / "subagents"
        write(agents / "agent-1.jsonl", [assistant("2026-12-26T10:02:00Z", "b", "claude-haiku-5-5", output_tokens=10**6)])
        write(agents / "agent-old.jsonl", [assistant("2026-12-26T08:00:00Z", "c", output_tokens=10**6)])

        report = self.report(extra=1.5)
        self.assertEqual(report.subagents, 1)
        self.assertAlmostEqual(report.agents.usd, 0.5)
        self.assertAlmostEqual(report.total_usd, 2.0)

    def test_sums_sessions_across_resumes_and_reports_latest_context(self):
        write(self.projects / "-repo" / "s1.jsonl", [
            marker_line("2026-12-26T10:00:00Z"),
            assistant("2026-12-26T10:01:00Z", "a", output_tokens=1_000_000, cache_read_input_tokens=50_000),
        ])
        write(self.projects / "-repo-worktree" / "s2.jsonl", [
            marker_line("2026-12-27T10:00:00Z"),
            assistant("2026-12-27T10:01:00Z", "b", output_tokens=1_000_000, input_tokens=5, cache_read_input_tokens=120_000),
        ])
        report = self.report()
        self.assertEqual(report.sessions, 2)
        self.assertAlmostEqual(report.claude_usd, 40 + 0.17 * 0.2 + 5 * 4 / 1e6, places=4)

    def test_check_exits_3_when_spent_plus_projected_passes_the_cap(self):
        write(self.projects / "-repo" / "s1.jsonl", [
            marker_line("2026-12-26T10:00:00Z"),
            assistant("2026-12-26T10:01:00Z", "a", output_tokens=500_000),  # $10
        ])
        base = ["--projects-dir", str(self.projects), "check", RUN, "--cap", "20"]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cost.main(base + ["--projected", "9"]), 0)
            self.assertEqual(cost.main(base + ["--projected", "11"]), cost.EXIT_OVER_CAP)

    def test_warns_when_nothing_is_marked(self):
        out = io.StringIO()
        with redirect_stdout(out):
            cost.main(["--projects-dir", str(self.projects), "report", RUN])
        self.assertIn("no transcript carries the marker", out.getvalue())


if __name__ == "__main__":
    unittest.main()
