"""The shared Kenya identifiers corpus (tests/identifiers_corpus), under this app's policy.

Every value in the corpus is synthetic. See tests/identifiers_corpus/CORPUS_VERSION.
"""

from __future__ import annotations

import time

import pytest
from identifiers_corpus.pytest_runner import failures, load_cases, policy_kinds

from feedback_triage.pii import scrub

APP = "feedback-triage"
CASES = load_cases()
KINDS = policy_kinds(APP)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_identifiers_corpus(case):
    assert failures(case, scrub(case["text"]).text, KINDS) == []


def _seconds(text: str) -> float:
    start = time.perf_counter()
    scrub(text)
    return time.perf_counter() - start


def test_scrub_time_grows_linearly_on_long_text():
    # All corpus texts, repeated: 10x the text should take about 10x the time, not 100x.
    para = " ".join(c["text"] for c in CASES)
    _seconds(para)
    small = min(_seconds(para * 2) for _ in range(3))
    large = min(_seconds(para * 20) for _ in range(3))
    assert large < small * 10 * 3, (small, large)


@pytest.mark.parametrize(
    "text",
    [
        ("1.0001" + " " * 200) * 250,  # decimals followed by long whitespace (GPS rule)
        "1" * 50_000,  # one long digit run (ID and phone rules)
        "0700 " * 10_000,  # many phone-like groups
        "ID " + "no " * 16_000,  # a cue followed by endless filler words
        "born " + "is " * 16_000,  # a date-of-birth cue followed by endless filler words
        "abc1" * 12_500,  # M-Pesa-like letters and digits
        "my name is " * 4_500,  # endless name cues
        "a." * 25_000,  # one long dotted token (email rule)
    ],
    ids=[
        "decimal-spaces",
        "digits",
        "phone-groups",
        "id-fillers",
        "dob-fillers",
        "mpesa-like",
        "name-cues",
        "dotted-token",
    ],
)
def test_pathological_inputs_are_fast(text):
    assert _seconds(text) < 2.0
