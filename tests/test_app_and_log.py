from __future__ import annotations

import pytest

from feedback_triage.config import PROJECT_ROOT
from feedback_triage.log import build_log, report_markdown
from feedback_triage.triage import Triager


def test_log_and_report_from_rules_only_triage():
    msgs = [
        ("A", "Asante sana kwa msaada"),
        ("B", "alinitaka tulale ndio nipate pesa"),
        ("C", "Walitaka hongo ili niandikishwe"),
    ]
    out = Triager(None).triage(msgs)
    meta = {m: {"channel": "sms", "language": "sw", "received_on": "2026-11-03"} for m, _ in msgs}
    con = build_log(out, meta)
    assert con.execute("select count(*) from escalations").fetchone()[0] == 1
    report = report_markdown(con, "November 2026")
    assert "1 escalated to the safeguarding focal person" in report
    assert "| safeguarding |" not in report  # never listed with ordinary feedback


streamlit = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402


def test_app_rules_only(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    at = AppTest.from_file(str(PROJECT_ROOT / "app" / "streamlit_app.py"), default_timeout=60)
    at.run()
    at.text_area[0].set_value("Asante sana\nanataka tulale ndio nipate pesa").run()
    at.button[0].click().run()
    assert not at.exception
    assert any("escalated to the safeguarding focal person" in e.value for e in at.error)


def test_app_live_with_no_budget_uses_rules(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "0")
    monkeypatch.setenv("DAILY_BUDGET_USD", "0")
    at = AppTest.from_file(str(PROJECT_ROOT / "app" / "streamlit_app.py"), default_timeout=60)
    at.run()
    assert not at.exception
    assert "rules only" in at.button[0].label
