"""Triage a file of messages and write the log and the monthly report.

    MOCK_LLM=0 uv run python scripts/triage_file.py data/messages.jsonl out/   # Haiku, ~$0.02
    uv run python scripts/triage_file.py data/messages.jsonl out/              # rules only, free

Input: JSONL with id, text and optionally channel, language, received_on.
Output: out/feedback_log.csv, out/report.md, out/escalations.csv (ids and routing only).
"""

from __future__ import annotations

import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

from feedback_triage.config import Settings
from feedback_triage.log import build_log, report_markdown
from feedback_triage.triage import Triager


def main() -> int:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    rows = [json.loads(line) for line in src.open()]
    rng = random.Random(1)  # synthetic receive dates for the sample data, November 2026
    meta = {
        r["id"]: {
            "channel": r.get("channel", "sms"),
            "language": r.get("language", ""),
            "received_on": r.get("received_on")
            or str(date(2026, 11, 1) + timedelta(rng.randint(0, 29))),
        }
        for r in rows
    }
    settings = Settings.from_env()
    llm = None
    if not settings.mock_llm:
        from feedback_triage.llm import Claude

        llm = Claude(settings.model, settings.effort)
    triager = Triager(llm, settings.batch_size, settings.run_budget_usd)
    triaged = triager.triage([(r["id"], r["text"]) for r in rows])
    con = build_log(triaged, meta)
    out.mkdir(parents=True, exist_ok=True)
    con.execute(
        f"copy (select * exclude (summary) from feedback order by id) to '{out / 'feedback_log.csv'}' (header)"
    )
    con.execute(f"copy (select * from escalations) to '{out / 'escalations.csv'}' (header)")
    (out / "report.md").write_text(report_markdown(con, "November 2026"))
    print(
        f"{len(rows)} messages, ${triager.stats.cost_usd:.3f}; wrote {out}/feedback_log.csv, escalations.csv, report.md"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
