"""Streamlit app: paste feedback messages, see them scrubbed, triaged, escalated or drafted.

    uv sync --extra app
    uv run streamlit run app/streamlit_app.py

MOCK_LLM=1 (default): rules only (safeguarding screen + keyword categories), no model.
MOCK_LLM=0: Claude triages (TRIAGE_MODEL, default claude-haiku-5-5) within DAILY_BUDGET_USD
(default 1.00) shared by all visitors and MAX_RUNS_PER_SESSION (default 10).
"""

from __future__ import annotations

import json
import os

import pandas as pd
import streamlit as st

try:
    for _k, _v in st.secrets.items():
        if isinstance(_v, str | int | float | bool):
            os.environ.setdefault(_k, str(_v))
except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
    pass

from feedback_triage.config import PROJECT_ROOT, Settings  # noqa: E402
from feedback_triage.daily_budget import DailyBudget  # noqa: E402
from feedback_triage.triage import Triager  # noqa: E402

MAX_MESSAGES = 20
WORST_CASE_USD = 0.03

st.set_page_config(page_title="Community feedback triage", layout="wide")
settings = Settings.from_env()
live = not settings.mock_llm
daily = DailyBudget(
    PROJECT_ROOT / "data" / "usage.json", float(os.getenv("DAILY_BUDGET_USD", "1.00"))
)
per_session = int(os.getenv("MAX_RUNS_PER_SESSION", "10"))
st.session_state.setdefault("runs", 0)
samples = [json.loads(line) for line in (PROJECT_ROOT / "data" / "messages.jsonl").open()]
examples = "\n".join(
    s["text"] for s in samples if s["split"] == "dev" and s["category"] != "safeguarding"
)[:2500]

st.title("Community feedback triage")
st.caption(
    "SMS, WhatsApp and hotline feedback in Kiswahili, Sheng and English: identifying details "
    "removed, sorted into categories, safeguarding concerns sent to a person, reply drafts for "
    "staff to approve. [Code and evaluation](https://github.com/gondamol/feedback-triage)"
)
tri_tab, report_tab, eval_tab = st.tabs(["Triage messages", "Monthly report", "Evaluation"])

with tri_tab:
    text = st.text_area(
        f"One message per line (up to {MAX_MESSAGES}). Synthetic examples are filled in.",
        value=examples,
        height=220,
    )
    st.caption("Please use synthetic text only in this public demo.")
    can_live = live and st.session_state["runs"] < per_session and daily.allow(WORST_CASE_USD)
    if live and not can_live:
        st.info(
            "Today's budget for live triage has been used, so the rules (screen and "
            "keywords, no model) will triage. They miss most indirect safeguarding concerns."
        )
    label = f"Triage with {settings.model}" if can_live else "Triage with rules only"
    if st.button(label, type="primary") and text.strip():
        lines = [x.strip() for x in text.splitlines() if x.strip()][:MAX_MESSAGES]
        llm = None
        if can_live:
            from feedback_triage.llm import Claude

            llm = Claude(settings.model, settings.effort)
        triager = Triager(llm, settings.batch_size, WORST_CASE_USD * 2)
        batch = [(f"M{i + 1:02d}", x) for i, x in enumerate(lines)]
        with st.spinner("Triaging..."):
            try:
                out = triager.triage(batch)
            except Exception as e:  # model unavailable: bad key, outage, rate limit
                st.warning(
                    f"The live model could not be reached ({type(e).__name__}), so the rules "
                    "(screen and keywords) triaged these instead."
                )
                llm = None
                triager = Triager(None)
                out = triager.triage(batch)
        if llm:
            daily.record(triager.stats.cost_usd)
            st.session_state["runs"] += 1
        escalated = [t for t in out if t.safeguarding]
        if escalated:
            st.error(
                f"{len(escalated)} message(s) escalated to the safeguarding focal person: "
                + ", ".join(
                    f"{t.id} ({'screen, not sent to a model' if t.escalated_by == 'screen' else 'flagged by the model'})"
                    for t in escalated
                )
                + ". No automatic reply is drafted for these."
            )
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "id": t.id,
                        "message (scrubbed)": t.text,
                        "category": t.category,
                        "urgency": t.urgency,
                        "route to": t.team,
                        "summary": t.summary,
                        "reply draft (staff approve)": t.reply,
                        "draft flags": "; ".join(t.reply_flags),
                    }
                    for t in out
                ]
            ),
            width="stretch",
            hide_index=True,
        )
        st.caption(
            f"{len(out)} messages · {len(escalated)} escalated · "
            + (f"${triager.stats.cost_usd:.4f}" if llm else "rules only, no model")
        )

with report_tab:
    path = PROJECT_ROOT / "evals" / "sample_output" / "report.md"
    if path.exists():
        st.markdown(path.read_text())

with eval_tab:
    path = PROJECT_ROOT / "evals" / "results.md"
    if path.exists():
        st.markdown(path.read_text())

with st.sidebar:
    st.markdown(f"**Triage:** {settings.model if live else 'rules only (MOCK_LLM=1)'}")
    if live:
        st.markdown(f"Your live runs left: **{per_session - st.session_state['runs']}**")
    st.caption("Synthetic messages. All senders, staff and places are invented.")
