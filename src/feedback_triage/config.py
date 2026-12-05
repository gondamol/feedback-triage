"""Settings, prices and the feedback categories."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# USD per million tokens: input, output, cache read, cache write (5-minute).
PRICES = {
    "claude-opus-5-5": (4.00, 20.00, 0.20, 5.00),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10, 2.50),
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
}

# Categories used by community feedback and response mechanisms (CFRM) in aid programmes.
CATEGORIES = {
    "appreciation": "Thanks or praise for the programme or staff.",
    "information_request": "Asks how the programme works: dates, amounts, locations, eligibility rules.",
    "assistance_request": "Asks for help for themselves or someone else: food, cash, medical, transport.",
    "service_quality": "Complains about delays, missed or reduced payments, poor quality goods or services, waiting.",
    "targeting_eligibility": "Says they or others were wrongly left out of, or included in, the programme lists.",
    "staff_conduct": "Complains about how staff or volunteers behave (rude, absent, unfair), with no sexual, violent or abusive element.",
    "fraud_corruption": "Alleges bribes, payments demanded to register, diverted cash, ghost beneficiaries or theft.",
    "safeguarding": (
        "Any sign of sexual exploitation or abuse (including favours demanded in exchange for "
        "help), harassment, violence or threats by staff, volunteers or partners, abuse or neglect "
        "of a child, or someone at risk of harm, including self-harm. Hints count."
    ),
    "suggestion": "A suggestion to improve the programme.",
    "other": "Anything else, or unclear.",
}
URGENCY = ["high", "medium", "low"]
TEAMS = {
    "safeguarding": "Safeguarding focal person",
    "fraud_corruption": "Country director (confidential)",
    "targeting_eligibility": "MEAL / targeting",
    "service_quality": "Programme / payments",
    "staff_conduct": "Programme manager",
    "assistance_request": "Case management",
    "information_request": "Community engagement",
    "appreciation": "Community engagement",
    "suggestion": "MEAL / programme",
    "other": "Community engagement",
}


@dataclass(frozen=True)
class Settings:
    model: str
    effort: str
    mock_llm: bool
    batch_size: int
    run_budget_usd: float
    db_path: Path

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv(PROJECT_ROOT / ".env")
        return cls(
            model=os.getenv("TRIAGE_MODEL", "claude-haiku-5-5"),
            effort=os.getenv("LLM_EFFORT", "low"),
            mock_llm=os.getenv("MOCK_LLM", "1") == "1",
            batch_size=int(os.getenv("BATCH_SIZE", "10")),
            run_budget_usd=float(os.getenv("RUN_BUDGET_USD", "2.00")),
            db_path=PROJECT_ROOT / os.getenv("FEEDBACK_DB_PATH", "data/feedback.duckdb"),
        )


def cost_usd(model: str, inp: int, out: int, cache_read: int = 0, cache_write: int = 0) -> float:
    p_in, p_out, p_cr, p_cw = PRICES.get(model, PRICES["claude-opus-5-5"])
    return (inp * p_in + out * p_out + cache_read * p_cr + cache_write * p_cw) / 1e6
