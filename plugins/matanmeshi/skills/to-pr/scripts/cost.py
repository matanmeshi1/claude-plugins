#!/usr/bin/env python3
"""Measure what a to-pr run has cost, from Claude Code's session transcripts.

A run is identified by its run id (the spec folder's name). Every session that works on the run prints
a marker with `cost.py mark <run-id>`; the marker lands in that session's transcript. A session counts
from its first marker on, together with the subagents it started after that point.

  cost.py mark   <run-id>
  cost.py report <run-id> [--extra-usd N] [--json]
  cost.py check  <run-id> --cap USD [--projected USD] [--extra-usd N]   (exit 3 when over the cap)

Only the standard library is used. Transcripts are read, never written.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

MARKER_PREFIX = "to-pr-run:"
EXIT_OVER_CAP = 3
DEFAULT_PROJECTS_DIR = Path.home() / ".claude" / "projects"
PRICES_FILE = Path(__file__).with_name("prices.json")
SCAN_DAYS = 60


@dataclass
class Totals:
    usd: float = 0.0
    by_model: dict[str, float] = field(default_factory=dict)
    unpriced_models: set[str] = field(default_factory=set)

    def add(self, model: str, usd: float) -> None:
        self.usd += usd
        self.by_model[model] = self.by_model.get(model, 0.0) + usd

    def merge(self, other: Totals) -> None:
        for model, usd in other.by_model.items():
            self.add(model, usd)
        self.unpriced_models |= other.unpriced_models


@dataclass
class Report:
    run_id: str
    sessions: int = 0
    subagents: int = 0
    main: Totals = field(default_factory=Totals)
    agents: Totals = field(default_factory=Totals)
    extra_usd: float = 0.0
    context_tokens: int | None = None

    @property
    def claude_usd(self) -> float:
        return self.main.usd + self.agents.usd

    @property
    def total_usd(self) -> float:
        return self.claude_usd + self.extra_usd


def marker(run_id: str) -> str:
    return f"{MARKER_PREFIX}{run_id}"


def load_prices(path: Path = PRICES_FILE) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def rates_for(model: str, prices: dict) -> dict | None:
    matches = [key for key in prices["models"] if model.startswith(key)]
    return prices["models"][max(matches, key=len)] if matches else None


def message_usd(message: dict, prices: dict, totals: Totals) -> float:
    """The cost of one assistant message, from its `usage`."""
    usage = message.get("usage") or {}
    model = message.get("model") or ""
    rates = rates_for(model, prices)
    if rates is None:
        if not any(isinstance(v, int) and v for v in usage.values()):
            return 0.0  # a synthetic message: nothing was billed
        totals.unpriced_models.add(model)
        rates = rates_for(prices["fallback_model"], prices)

    fresh = usage.get("input_tokens", 0) or 0
    read = usage.get("cache_read_input_tokens", 0) or 0
    written = usage.get("cache_creation_input_tokens", 0) or 0
    split = usage.get("cache_creation") or {}
    written_1h = split.get("ephemeral_1h_input_tokens", 0) or 0
    written_5m = split.get("ephemeral_5m_input_tokens", written - written_1h) or 0
    output = usage.get("output_tokens", 0) or 0

    over = rates.get("long_context_over")
    if over and fresh + read + written > over:
        rates = rates["long"]

    usd = (
        fresh * rates["input"]
        + read * rates["read"]
        + written_5m * rates["write_5m"]
        + written_1h * rates["write_1h"]
        + output * rates["output"]
    ) / 1_000_000
    if usage.get("speed") == "fast":
        usd *= prices["fast_multiplier"]
    if usage.get("inference_geo") == "us":
        usd *= 1.1
    searches = (usage.get("server_tool_use") or {}).get("web_search_requests", 0) or 0
    return usd + searches * prices["web_search_usd"]


def read_lines(path: Path):
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                yield line, json.loads(line)
            except json.JSONDecodeError:
                continue  # a line still being written


def marked_since(path: Path, needle: str) -> str | None:
    """The timestamp of the first line in a transcript that carries the marker, if any."""
    for line, entry in read_lines(path):
        if needle in line and entry.get("timestamp"):
            return entry["timestamp"]
    return None


def transcript_totals(path: Path, since: str, prices: dict) -> tuple[Totals, int | None]:
    """Cost of a transcript's assistant messages from `since` on, and its latest context size.

    A response with several content blocks is written as several lines with the same message id;
    the last one is kept.
    """
    latest: dict[str, dict] = {}
    for _, entry in read_lines(path):
        if entry.get("type") != "assistant" or (entry.get("timestamp") or "") < since:
            continue
        message = entry.get("message") or {}
        key = message.get("id") or entry.get("requestId") or entry.get("uuid")
        latest[key] = message

    totals = Totals()
    context = None
    for message in latest.values():
        totals.add(message.get("model") or "unknown", message_usd(message, prices, totals))
        usage = message.get("usage") or {}
        context = (
            (usage.get("input_tokens", 0) or 0)
            + (usage.get("cache_read_input_tokens", 0) or 0)
            + (usage.get("cache_creation_input_tokens", 0) or 0)
        ) or context
    return totals, context


def build_report(run_id: str, projects_dir: Path, prices: dict, extra_usd: float = 0.0) -> Report:
    report = Report(run_id=run_id, extra_usd=extra_usd)
    needle = marker(run_id)
    cutoff = time.time() - SCAN_DAYS * 86400
    latest_session = ""

    for session in sorted(projects_dir.glob("*/*.jsonl")):
        if session.stat().st_mtime < cutoff:
            continue
        since = marked_since(session, needle)
        if since is None:
            continue
        report.sessions += 1
        totals, context = transcript_totals(session, since, prices)
        report.main.merge(totals)
        if context is not None and session.stat().st_mtime >= _mtime(latest_session):
            latest_session, report.context_tokens = str(session), context

        for agent in sorted((session.parent / session.stem / "subagents").glob("*.jsonl")):
            agent_totals, _ = transcript_totals(agent, since, prices)
            if agent_totals.by_model:
                report.subagents += 1
                report.agents.merge(agent_totals)
    return report


def _mtime(path: str) -> float:
    return Path(path).stat().st_mtime if path else 0.0


def render(report: Report) -> str:
    by_model = Totals()
    by_model.merge(report.main)
    by_model.merge(report.agents)
    models = ", ".join(f"{m} ${usd:.2f}" for m, usd in sorted(by_model.by_model.items(), key=lambda i: -i[1]))
    lines = [
        f"run {report.run_id}: ${report.total_usd:.2f} "
        f"(Claude ${report.claude_usd:.2f} + external ${report.extra_usd:.2f})",
        f"  sessions {report.sessions}: main ${report.main.usd:.2f}, "
        f"subagents ${report.agents.usd:.2f} in {report.subagents}",
        f"  by model: {models or 'none'}",
    ]
    if report.context_tokens is not None:
        lines.append(f"  context of the latest session: {report.context_tokens // 1000}k tokens")
    if by_model.unpriced_models:
        lines.append(f"  WARNING: priced as the fallback model: {', '.join(sorted(by_model.unpriced_models))}")
    if report.sessions == 0:
        lines.append(f"  WARNING: no transcript carries the marker; run `cost.py mark {report.run_id}` first")
    return "\n".join(lines)


def as_json(report: Report) -> str:
    return json.dumps(
        {
            "run_id": report.run_id,
            "total_usd": round(report.total_usd, 4),
            "claude_usd": round(report.claude_usd, 4),
            "extra_usd": report.extra_usd,
            "main_usd": round(report.main.usd, 4),
            "subagents_usd": round(report.agents.usd, 4),
            "sessions": report.sessions,
            "subagents": report.subagents,
            "context_tokens": report.context_tokens,
        }
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--projects-dir", type=Path, default=DEFAULT_PROJECTS_DIR)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("mark").add_argument("run_id")
    for name in ("report", "check"):
        p = sub.add_parser(name)
        p.add_argument("run_id")
        p.add_argument("--extra-usd", type=float, default=0.0, help="external AI spend (other providers)")
        if name == "report":
            p.add_argument("--json", action="store_true")
        else:
            p.add_argument("--cap", type=float, required=True)
            p.add_argument("--projected", type=float, default=0.0, help="estimated cost of the next phase")
    args = parser.parse_args(argv)

    if args.command == "mark":
        print(f"{marker(args.run_id)} {datetime.now(timezone.utc).isoformat()}")
        return 0

    report = build_report(args.run_id, args.projects_dir, load_prices(), args.extra_usd)
    if args.command == "report":
        print(as_json(report) if args.json else render(report))
        return 0

    print(render(report))
    after = report.total_usd + args.projected
    verdict = "OK" if after <= args.cap else "OVER CAP"
    print(f"{verdict}: spent ${report.total_usd:.2f} + projected ${args.projected:.2f} = ${after:.2f} "
          f"(cap ${args.cap:.2f})")
    return 0 if after <= args.cap else EXIT_OVER_CAP


if __name__ == "__main__":
    sys.exit(main())
