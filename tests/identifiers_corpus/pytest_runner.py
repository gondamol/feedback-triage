"""Reference runner for the Kenya identifiers corpus (Python, standard library only).

Vendor this file next to a pinned copy of cases.json and policy.json, then write a test:

    import pytest
    from tests.identifiers_corpus.pytest_runner import load_cases, policy_kinds, failures
    from myapp.pii import scrub

    CASES = load_cases()
    KINDS = policy_kinds("feedback-triage")

    @pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
    def test_identifiers_corpus(case):
        assert failures(case, scrub(case["text"]).text, KINDS) == []

Command line (prints pass counts; exit code 1 if any case fails):

    python pytest_runner.py --app feedback-triage --scrub feedback_triage.pii:scrub [--corpus DIR]

The leak check must stay identical to runners/vitest_runner.ts.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Kinds whose value is checked whole (case-insensitive). Other kinds are numeric and are also
# split into fragments, so that a partly redacted number ("[PHONE] 000 123") still counts as leaked.
WHOLE_VALUE_KINDS = {"person_name_cued", "email", "mpesa_code", "passport", "gps"}


def _corpus_dir(corpus: str | Path | None) -> Path:
    if corpus is not None:
        return Path(corpus)
    # Vendored layout: cases.json beside this file; repo layout: one level up.
    return HERE if (HERE / "cases.json").exists() else HERE.parent


def load_cases(corpus: str | Path | None = None) -> list[dict]:
    return json.loads((_corpus_dir(corpus) / "cases.json").read_text(encoding="utf-8"))


def policy_kinds(app: str, corpus: str | Path | None = None) -> set[str]:
    policy = json.loads((_corpus_dir(corpus) / "policy.json").read_text(encoding="utf-8"))
    return set(policy["apps"][app]["redact"])


def fragments(kind: str, value: str) -> list[str]:
    """The pieces of an expected value that must all be gone from the output."""
    if kind in WHOLE_VALUE_KINDS:
        return [value]
    parts = [
        p for p in re.split(r"[^0-9A-Za-z]+", value) if len(p) >= 3 and any(c.isdigit() for c in p)
    ]
    return parts or [value]


def leaked(kind: str, value: str, output: str) -> bool:
    for frag in fragments(kind, value):
        if re.search(rf"(?<![0-9A-Za-z]){re.escape(frag)}(?![0-9A-Za-z])", output, re.IGNORECASE):
            return True
    return False


def kept(keep: str, output: str) -> bool:
    """must_keep values are matched whole: "54" is not kept by "154"."""
    return re.search(rf"(?<![0-9A-Za-z]){re.escape(keep)}(?![0-9A-Za-z])", output) is not None


def failures(case: dict, output: str, kinds: set[str]) -> list[str]:
    """Empty list when the case passes; otherwise one message per leak or destroyed value."""
    out = []
    for exp in case["expected"]:
        if exp["kind"] in kinds and leaked(exp["kind"], exp["value"], output):
            out.append(f"LEAKED {exp['kind']} {exp['value']!r}")
    for keep in case["must_keep"]:
        if not kept(keep, output):
            out.append(f"DESTROYED {keep!r}")
    return out


def run(scrub, kinds: set[str], cases: list[dict]) -> tuple[int, dict[str, list[str]]]:
    failed = {}
    for c in cases:
        f = failures(c, scrub(c["text"]), kinds)
        if f:
            failed[c["id"]] = f
    return len(cases) - len(failed), failed


def main(argv: list[str] | None = None) -> int:
    import argparse
    import importlib

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--app", required=True)
    ap.add_argument(
        "--scrub",
        required=True,
        help="module:function; the function returns text or an object with .text",
    )
    ap.add_argument("--corpus")
    a = ap.parse_args(argv)
    mod, fn = a.scrub.split(":")
    f = getattr(importlib.import_module(mod), fn)

    def scrub(t: str) -> str:
        r = f(t)
        return r if isinstance(r, str) else r.text

    cases = load_cases(a.corpus)
    passed, failed = run(scrub, policy_kinds(a.app, a.corpus), cases)
    for cid, msgs in failed.items():
        print(cid, "; ".join(msgs))
    print(f"{a.app}: {passed}/{len(cases)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
