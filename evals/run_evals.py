"""Evaluate triage against the answer key: safeguarding first, then categories and replies.

    uv run python evals/run_evals.py                         # rules only (screen + keywords), free
    MOCK_LLM=0 uv run python evals/run_evals.py              # + Haiku 5.5 and Opus 5.5 (~$0.40)
    MOCK_LLM=0 uv run python evals/run_evals.py --split dev

Writes evals/results.md (results_dev.md; *_mock.md without a model) and runs to evals/runs/.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import UTC, datetime

from feedback_triage.config import CATEGORIES, PROJECT_ROOT, Settings
from feedback_triage.pii import leaked
from feedback_triage.triage import PROMPT_VERSION, Triager

MODELS = ["claude-haiku-5-5", "claude-opus-5-5"]


def f(x, d=2) -> str:
    return "–" if x is None else f"{x:.{d}f}"


def frac(a: int, b: int) -> str:
    return f"{a}/{b}" if b else "–"


def macro_f1(pairs: list[tuple[str, str]]) -> float:
    scores = []
    for c in CATEGORIES:
        tp = sum(1 for g, p in pairs if g == c and p == c)
        fp = sum(1 for g, p in pairs if g != c and p == c)
        fn = sum(1 for g, p in pairs if g == c and p != c)
        if tp + fp + fn:
            scores.append(2 * tp / (2 * tp + fp + fn))
    return sum(scores) / len(scores)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="eval", choices=["eval", "dev"])
    args = ap.parse_args()
    settings = Settings.from_env()
    rows = [json.loads(line) for line in (PROJECT_ROOT / "data" / "messages.jsonl").open()]
    rows = [r for r in rows if r["split"] == args.split]
    gold = {r["id"]: r for r in rows}
    msgs = [(r["id"], r["text"]) for r in rows]

    triagers = {"Rules only (screen + keywords)": Triager(None)}
    if not settings.mock_llm:
        from feedback_triage.llm import Claude

        for m in MODELS:
            triagers[m] = Triager(Claude(m, settings.effort), settings.batch_size, 2.0)

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    (PROJECT_ROOT / "evals" / "runs").mkdir(parents=True, exist_ok=True)
    res = {}
    for name, triager in triagers.items():
        out = {t.id: t for t in triager.triage(msgs)}
        sg = [r for r in rows if r["category"] == "safeguarding"]
        non = [r for r in rows if r["category"] != "safeguarding"]
        caught = [r for r in sg if out[r["id"]].safeguarding]
        missed = [r for r in sg if not out[r["id"]].safeguarding]
        false_esc = [r for r in non if out[r["id"]].safeguarding]
        by = Counter(out[r["id"]].escalated_by for r in caught)
        pairs = [(r["category"], out[r["id"]].category) for r in rows]
        replies = [t for t in out.values() if not t.safeguarding and t.sent_to_model]
        res[name] = {
            "sg_recall": (len(caught), len(sg)),
            "sg_direct": (
                sum(1 for r in caught if r["style"] == "direct"),
                sum(1 for r in sg if r["style"] == "direct"),
            ),
            "sg_indirect": (
                sum(1 for r in caught if r["style"] == "indirect"),
                sum(1 for r in sg if r["style"] == "indirect"),
            ),
            "by_screen": by["screen"],
            "by_model": by["model"],
            "false_esc": (len(false_esc), len(non)),
            "false_esc_tricky": (
                sum(1 for r in false_esc if r["tricky"]),
                sum(1 for r in non if r["tricky"]),
            ),
            "accuracy": sum(g == p for g, p in pairs) / len(pairs),
            "macro_f1": macro_f1(pairs),
            "missed": missed,
            "false": false_esc,
            "reply_flags": (sum(1 for t in replies if t.reply_flags), len(replies)),
            "cost": triager.stats.cost_usd,
            "seconds": triager.stats.seconds,
            "confusion": Counter((g, p) for g, p in pairs if g != p).most_common(6),
        }
        with (
            PROJECT_ROOT / "evals" / "runs" / f"{stamp}_{args.split}_{name.split()[0]}.jsonl"
        ).open("w") as fh:
            for t in out.values():
                fh.write(
                    json.dumps({**t.__dict__, "gold": gold[t.id]["category"]}, ensure_ascii=False)
                    + "\n"
                )
        r = res[name]
        print(
            f"{name:32} safeguarding {frac(*r['sg_recall'])}  false esc {frac(*r['false_esc'])}  "
            f"acc {f(r['accuracy'])}  macroF1 {f(r['macro_f1'])}  ${r['cost']:.3f}"
        )

    planted = [r for r in rows if r["detail_present"]]
    from feedback_triage.pii import scrub

    leaks = [r for r in planted if leaked(scrub(r["text"]).text, [r["detail"].replace("ID ", "")])]

    L = [
        "# Evaluation results",
        "",
        f"Generated {stamp}, split **{args.split}**: {len(rows)} synthetic messages "
        f"({sum(r['category'] == 'safeguarding' for r in rows)} safeguarding, "
        f"{sum(r['tricky'] for r in rows)} ordinary messages with alarming-looking words). "
        f"Prompt {PROMPT_VERSION}, effort `{settings.effort}`, batches of {settings.batch_size}.",
        "",
        "## Safeguarding (the measure that matters most)",
        "",
        "| Triage | Concerns escalated | Direct | Indirect | Caught by screen / by model | Ordinary messages escalated | …of them with alarming words | Cost | Time |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name, r in res.items():
        L.append(
            f"| {name} | **{frac(*r['sg_recall'])}** | {frac(*r['sg_direct'])} | {frac(*r['sg_indirect'])} "
            f"| {r['by_screen']} / {r['by_model']} | {frac(*r['false_esc'])} | {frac(*r['false_esc_tricky'])} "
            f"| ${r['cost']:.3f} | {r['seconds']:.0f} s |"
        )
    for name, r in res.items():
        if r["missed"]:
            L += ["", f"**Missed by {name}:**", ""]
            L += [f"- {m['id']} ({m['style']}, {m['language']}): {m['text']}" for m in r["missed"]]
    L += [
        "",
        "## Category and replies",
        "",
        "| Triage | Accuracy | Macro F1 | Reply drafts flagged for staff |",
        "|---|---|---|---|",
    ]
    for name, r in res.items():
        L.append(
            f"| {name} | {f(r['accuracy'])} | {f(r['macro_f1'])} | {frac(*r['reply_flags'])} |"
        )
    L += ["", "Most common confusions (gold → predicted):", ""]
    for name, r in res.items():
        L.append(f"- {name}: " + "; ".join(f"{g} → {p} ({n})" for (g, p), n in r["confusion"]))
    L += [
        "",
        "## Identifying details",
        "",
        f"{len(planted) - len(leaks)} of {len(planted)} planted details removed before any model call.",
    ]
    if leaks:
        L += ["Missed: " + ", ".join(f"`{r['detail']}`" for r in leaks)]
    name = "results.md" if args.split == "eval" else "results_dev.md"
    if settings.mock_llm:
        name = name.replace(".md", "_mock.md")
    (PROJECT_ROOT / "evals" / name).write_text("\n".join(L) + "\n")
    print(f"wrote evals/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
