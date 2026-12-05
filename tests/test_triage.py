from __future__ import annotations

import json

from feedback_triage.llm import Reply
from feedback_triage.screen import screen
from feedback_triage.triage import Triager, keyword_category, reply_problems


class FakeLLM:
    """Returns fixed answers and records exactly what text it was sent."""

    model = "claude-haiku-5-5"

    def __init__(self, answers: dict):
        self.answers = answers
        self.seen: list[str] = []

    def json(self, system, user, schema, max_tokens=8000):
        items = json.loads(user.split("\n", 1)[1])
        self.seen += [i["message"] for i in items]
        data = {"messages": [self.answers[i["id"]] | {"id": i["id"]} for i in items]}
        return Reply(data, self.model, 100, 50, 0.0001, "end_turn")


def answer(cat="service_quality", sg=False, reply="Asante, timu itafuatilia."):
    return {
        "category": cat,
        "urgency": "medium",
        "safeguarding": sg,
        "summary": "s",
        "reply": reply,
    }


def test_screen_matches_go_to_a_person_and_never_to_the_model():
    llm = FakeLLM({"m2": answer()})
    out = Triager(llm).triage(
        [
            ("m1", "Yule officer alisema nilale naye ndio aniweke kwa list"),
            ("m2", "Pesa ya mwezi huu haijafika bado"),
        ]
    )
    m1, m2 = out
    assert m1.safeguarding and m1.escalated_by == "screen" and not m1.sent_to_model
    assert m1.reply == "" and m1.team == "Safeguarding focal person"
    assert all("officer" not in s for s in llm.seen)  # the concern was not sent out
    assert m2.category == "service_quality" and m2.sent_to_model


def test_model_flag_escalates_even_with_another_category():
    llm = FakeLLM({"m1": answer(cat="staff_conduct", sg=True, reply="Asante")})
    (t,) = Triager(llm).triage([("m1", "The man from the office keeps calling me at night")])
    assert t.safeguarding and t.escalated_by == "model" and t.category == "safeguarding"
    assert t.reply == ""


def test_identifiers_are_scrubbed_before_the_model():
    llm = FakeLLM({"m1": answer()})
    Triager(llm).triage([("m1", "Naitwa Akinyi, namba 0712 345 678, sijapokea pesa")])
    assert "Akinyi" not in llm.seen[0] and "0712" not in llm.seen[0]


def test_reply_problems():
    assert reply_problems("Asante, timu itakufuatilia.") == []
    assert "may promise money, amounts or dates" in reply_problems("Utapokea KSh 2000 kesho")
    assert "contains a placeholder" in reply_problems("Asante [NAME]")


def test_screen_signals():
    assert screen("anataka tulale ndio nipate msaada") == ["sexual exploitation / abuse"]
    assert screen("nataka kufa") == ["self-harm"]
    assert screen("Asante sana kwa msaada wa mwezi huu") == []


def test_keyword_baseline_category():
    assert keyword_category("Walitaka hongo ili niandikishwe") == "fraud_corruption"
    assert keyword_category("Asante sana") == "appreciation"


def test_screen_matches_whole_words_only():
    assert screen("Niko Kisumu, naomba msaada") == []
    assert screen("alikuja na kisu") == ["violence / threats"]
