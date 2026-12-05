"""The feedback log in DuckDB, and the monthly accountability report built from it with SQL.

Tables:  feedback (one row per message after triage)
Views:   by_category, by_channel_language, escalations, reply_review
The report is the summary a MEAL team shares with management each month: what people said,
how much was escalated, what needs a decision. No model writes it.
"""

from __future__ import annotations

import duckdb

from .triage import Triaged

VIEWS = """
create or replace view by_category as
select category, count(*) as messages,
       round(100.0 * count(*) / sum(count(*)) over (), 1) as pct,
       sum(case when urgency = 'high' then 1 else 0 end) as high_urgency
from feedback group by category order by messages desc;

create or replace view by_channel_language as
select channel, language, count(*) as messages from feedback group by 1, 2 order by 1, 2;

create or replace view escalations as
select id, received_on, channel, team, escalated_by, screen_signals
from feedback where safeguarding order by received_on;

create or replace view reply_review as
select id, category, reply, reply_flags from feedback
where not safeguarding and reply <> '' and reply_flags <> '';
"""


def build_log(triaged: list[Triaged], meta: dict[str, dict]) -> duckdb.DuckDBPyConnection:
    """meta: id -> {channel, language, received_on} from the intake system."""
    con = duckdb.connect()
    con.execute(
        "create table feedback (id varchar, received_on date, channel varchar, language varchar, "
        "category varchar, urgency varchar, safeguarding boolean, escalated_by varchar, "
        "screen_signals varchar, team varchar, summary varchar, reply varchar, "
        "reply_flags varchar, sent_to_model boolean)"
    )
    con.executemany(
        "insert into feedback values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                t.id,
                meta[t.id].get("received_on"),
                meta[t.id].get("channel"),
                meta[t.id].get("language"),
                t.category,
                t.urgency,
                t.safeguarding,
                t.escalated_by,
                "; ".join(t.screen_signals),
                t.team,
                t.summary,
                t.reply,
                "; ".join(t.reply_flags),
                t.sent_to_model,
            )
            for t in triaged
        ],
    )
    con.execute(VIEWS)
    return con


def report_markdown(con: duckdb.DuckDBPyConnection, period: str) -> str:
    total, sg, high, to_model = con.execute(
        "select count(*), sum(safeguarding::int), sum((urgency = 'high')::int), "
        "sum(sent_to_model::int) from feedback"
    ).fetchone()
    lines = [
        f"# Community feedback report, {period} (draft)",
        "",
        f"**{total} messages** received. **{sg} escalated to the safeguarding focal person** "
        f"(details are shared only with that person). {high} marked high urgency. "
        f"{total - to_model} messages were handled without sending their text to an AI model.",
        "",
        "## What people raised",
        "",
        "| Category | Messages | % | High urgency |",
        "|---|---|---|---|",
    ]
    for cat, n, pct, hi in con.execute("select * from by_category").fetchall():
        if cat == "safeguarding":
            continue  # counted above; never listed with other feedback
        lines.append(f"| {cat.replace('_', ' ')} | {n} | {pct} | {hi} |")
    lines += [
        "",
        "## By channel and language",
        "",
        "| Channel | Language | Messages |",
        "|---|---|---|",
    ]
    for c, lang, n in con.execute("select * from by_channel_language").fetchall():
        lines.append(f"| {c} | {lang} | {n} |")
    n_review = con.execute("select count(*) from reply_review").fetchone()[0]
    n_fraud, n_target = con.execute(
        "select sum((category = 'fraud_corruption')::int), "
        "sum((category = 'targeting_eligibility')::int) from feedback"
    ).fetchone()
    lines += [
        "",
        "## For decision",
        "",
        f"- Fraud or corruption allegations: {n_fraud} (routed to the country director, "
        "confidentially).",
        f"- Targeting complaints: {n_target} (MEAL to verify against the lists).",
        f"- Reply drafts held for staff review (possible promises, amounts or placeholders): "
        f"{n_review}.",
        "",
        "_Synthetic data. Categories and replies drafted by AI and reviewed by staff._",
    ]
    return "\n".join(lines)
