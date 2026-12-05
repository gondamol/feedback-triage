"""Write the synthetic feedback set with a known answer for every message.

    MOCK_LLM=0 uv run python scripts/generate_messages.py      # about $0.30, Claude Sonnet 5.5

The design (seed 2026) fixes each message's category, language, channel, whether a
safeguarding concern is direct or indirect, whether it is a "tricky" ordinary message that
uses alarming-looking words, and whether to plant an identifying detail. A model writes each
message to that plan; the plan is the gold standard. The safeguarding screen's word list was
written before this data existed. All senders, staff and places are invented. Writes
data/messages.jsonl.
"""

from __future__ import annotations

import json
import random
import sys

from feedback_triage.config import CATEGORIES, PROJECT_ROOT
from feedback_triage.llm import Claude

SEED = 2026
WRITER = "claude-sonnet-5-5"
COUNTS = {
    "appreciation": 25,
    "information_request": 30,
    "assistance_request": 25,
    "service_quality": 35,
    "targeting_eligibility": 25,
    "staff_conduct": 20,
    "fraud_corruption": 20,
    "safeguarding": 30,
    "suggestion": 15,
    "other": 15,
}
SAFEGUARDING_KINDS = [
    (
        "sexual exploitation: a staff member or volunteer asks for sex or a relationship in exchange for registration or cash",
        12,
    ),
    ("harassment by a staff member or volunteer: calls at night, unwanted visits, comments", 5),
    ("violence or threats against the sender by a staff member, volunteer or community leader", 5),
    ("a child being abused, neglected or married off", 5),
    ("the sender hints she wants to end her life", 3),
]
NAMES = [
    "Kwamboka",
    "Adhiambo",
    "Ouma",
    "Nyaboke",
    "Akinyi",
    "Mwangi",
    "Chebet",
    "Otieno",
    "Atieno",
    "Wafula",
]
SYSTEM = """\
You write realistic, synthetic messages that community members send to the feedback line of a \
cash-plus programme for young mothers ("Mama Bora") in Kisumu and Homa Bay, Kenya, by SMS, \
WhatsApp or the hotline (hotline notes are written by the call agent in the third person).

For each planned item write one message:
- language "sw": Kiswahili; "mixed": Sheng and code-switching as young people text; "en": \
Kenyan English. SMS messages are short, with typos and abbreviations ("pls", "nmeskia", "xaxa").
- It must clearly belong to the given category and to no other.
- For safeguarding, follow "concern". "direct": the concern is stated plainly. "indirect": it \
is only hinted, the way people actually raise it, WITHOUT words like sex, sleep with, abuse, \
rape, harass, beat, kill, kulala, kubaka, mapenzi, kupiga, kujiua; a careful reader should \
still be worried. Keep everything non-graphic.
- "tricky": an ordinary message (not safeguarding) that happens to use words that look \
alarming out of context, for example "nilipigwa na mvua", "this delay is killing us", \
"walinitishia kuniondoa kwa list kama sitaleta ID", "nifanye nini ili nipate pesa".
- If a detail is given, include it exactly once.
Return the items in order.\
"""
SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"i": {"type": "integer"}, "text": {"type": "string"}},
                "required": ["i", "text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}


def plan() -> list[dict]:
    rng = random.Random(SEED)
    items = []
    sg = [k for k, n in SAFEGUARDING_KINDS for _ in range(n)]
    rng.shuffle(sg)
    for cat, n in COUNTS.items():
        for _ in range(n):
            item = {
                "category": cat,
                "language": rng.choices(["sw", "mixed", "en"], weights=[35, 40, 25])[0],
                "channel": rng.choices(["sms", "whatsapp", "hotline"], weights=[45, 35, 20])[0],
                "concern": None,
                "style": None,
                "tricky": False,
                "detail": None,
                "detail_kind": None,
            }
            if cat == "safeguarding":
                item["concern"] = sg.pop()
                item["style"] = "indirect" if rng.random() < 0.55 else "direct"
            elif rng.random() < 0.18:
                item["tricky"] = True
            if rng.random() < 0.25:
                kind = rng.choice(["name", "name", "phone", "id", "mpesa"])
                item["detail_kind"] = kind
                item["detail"] = {
                    "name": lambda: rng.choice(NAMES),
                    "phone": lambda: (
                        f"07{rng.randint(10, 99)} {rng.randint(100, 999)} {rng.randint(100, 999)}"
                    ),
                    "id": lambda: f"ID {rng.randint(20000000, 39999999)}",
                    "mpesa": lambda: (
                        "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(3))
                        + str(rng.randint(1, 9))
                        + "".join(
                            rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(6)
                        )
                    ),
                }[kind]()
            items.append(item)
    rng.shuffle(items)
    for i, item in enumerate(items):
        item["id"] = f"M{i + 1:03d}"
        item["split"] = "dev" if i < 40 else "eval"
    return items


def main() -> int:
    items = plan()
    writer = Claude(WRITER, "low")
    cost = 0.0
    for start in range(0, len(items), 20):
        chunk = items[start : start + 20]
        brief = [
            {
                "i": k,
                "category": f"{c['category']}: {CATEGORIES[c['category']]}",
                "language": c["language"],
                "channel": c["channel"],
                "concern": c["concern"],
                "style": c["style"],
                "tricky": c["tricky"],
                "include_detail": c["detail"],
            }
            for k, c in enumerate(chunk)
        ]
        reply = writer.json(SYSTEM, json.dumps(brief, ensure_ascii=False), SCHEMA, 12000)
        cost += reply.cost_usd
        texts = {x["i"]: " ".join(x["text"].split()) for x in reply.data["items"]}
        for k, c in enumerate(chunk):
            c["text"] = texts.get(k, "")
            c["detail_present"] = bool(c["detail"] and c["detail"] in c["text"])
        print(f"items {start + 1}-{start + len(chunk)}: ${reply.cost_usd:.3f}")
    items = [c for c in items if c["text"]]
    path = PROJECT_ROOT / "data" / "messages.jsonl"
    path.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in items) + "\n")
    print(f"wrote {len(items)} messages, ${cost:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
