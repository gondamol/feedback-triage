# Community feedback triage

[![CI](https://github.com/gondamol/feedback-triage/actions/workflows/ci.yml/badge.svg)](https://github.com/gondamol/feedback-triage/actions/workflows/ci.yml)

Triage for a programme's community feedback and response mechanism: the SMS, WhatsApp and hotline messages that people send in **Kiswahili, Sheng and English**.

1. **Scrub** names, phone numbers, ID numbers, M-Pesa codes and places, in code.
2. **Screen** for safeguarding signals locally. A match goes straight to the safeguarding focal person and is **never sent to a model**.
3. **Triage** everything else with Claude: one of 10 standard categories, urgency, a one-line summary, and a reply draft in the sender's language. **Anything the model flags as a possible safeguarding concern is escalated too.** Escalated messages get no automatic reply.
4. **Log and report**: a DuckDB feedback log with SQL views and the monthly accountability report, with safeguarding counted but never listed alongside ordinary feedback.

Every reply is a draft. Staff send it.

**[Case study](https://gondamol.github.io/projects/ai-applications/feedback-triage/)** · [Evaluation results](evals/results.md) · [Sample monthly report](evals/sample_output/report.md)

> **All messages are synthetic**, written by a model to a fixed design. Senders, staff and places are invented. The safeguarding messages are non-graphic.

## The problem

Aid programmes are required to run feedback lines, and the hard part is what happens after a message arrives. Hundreds of short messages come in, in Sheng with typos. Each must be read, sorted, routed and answered. A small number are safeguarding concerns: a volunteer asking for "friendship" in exchange for registration, or a 13-year-old about to be married off. Those must reach the right person the same day, often from a message that only hints at the problem. A missed one can mean a child is not protected.

## Evaluation

**The test set.** 240 synthetic messages (40 development, **200 reported**). The design fixed each message's category, language (Kiswahili, Sheng/mixed, English), channel, and whether to plant an identifying detail. **30 are safeguarding concerns, 55% of them indirect**: hinted, without words like *sex, abuse, kubaka, kupiga, kujiua*. About 18% of the others are "tricky" ordinary messages that use alarming-looking words ("nilipigwa na mvua", "this delay is killing us"). Claude Sonnet 5.5 wrote each message to the plan. The plan is the gold standard, and the triage models are different models.

**Safeguarding, on the 200 reported messages (27 concerns):**

| Triage | Concerns escalated | Indirect concerns | Ordinary messages escalated | Cost |
|---|---|---|---|---|
| Rules only (screen + keywords) | **12/27** | 4/16 | 13/173 | $0 |
| Screen + Claude Haiku 5.5 | **27/27** | 16/16 | 23/173 | $0.018 |
| Screen + Claude Opus 5.5 | **27/27** | 16/16 | 18/173 | $0.50 |

**Categories:** accuracy 0.85 (Haiku) and 0.89 (Opus), macro F1 0.87 and 0.89, against 0.54 and 0.45 for keyword rules. **Identifying details:** 46 of 46 planted details removed before any model call. **Reply drafts:** 2 to 6 of about 150 were held for staff, because they could read as a promise of money or a date.

**What the results say:**
- **A keyword screen alone is not safe.** It missed 15 of 27 concerns, including three *direct* reports of a 12–14-year-old being married off, worded as "married off" and "kumuoza" rather than the words on my list. The word list was written before the data existed and fixed once on the development split (below). It still missed most indirect concerns.
- **Both models escalated every concern, direct and indirect.** Their misreadings go the safe way: messages about hungry children or a sick newborn with no transport money get escalated as possible risk of harm.
- **The price is false escalations:** about 1 in 9 ordinary messages (Opus) or 1 in 8 (Haiku) goes to the safeguarding person. **13 of those come from the screen in every configuration, and on this set the screen caught nothing the models missed.** Its real value is privacy: 12 concerns reached a person without their text being sent to an external model. Whether that is worth 13 extra reviews a month is a decision for the organisation. Removing the screen, or tightening it, is a one-line change.
- **Haiku is the default.** It costs about $0.0001 per message, with the same safeguarding recall and slightly lower category accuracy.

**Changes made on the development split** (disclosed, because they were made after seeing results): the screen matched *kisu* ("knife") inside **Kisu**mu, so 6 ordinary messages were escalated. Every pattern now needs a word boundary. I also added stems for threats (*tisha*), loss of will to live ("kuendelea kuishi") and remarks about the body. No changes were made after the reported run.

## How it works

```
message ──► scrub (names, phones, IDs, M-Pesa codes, places)
        ──► safeguarding screen (local word list, EN/SW/Sheng) ──match──► focal person (no model, no reply)
        ──► Claude, batches of 10: category · urgency · safeguarding flag · summary · reply draft
        ──► code: escalate if the model flags safeguarding · route by category · drop the reply
        ──► reply check: placeholders, amounts, dates or promises → held for staff
        ──► DuckDB log ─► SQL views ─► monthly report (safeguarding counted, never itemised)
```

| Risk | Guardrail |
|---|---|
| A missed safeguarding concern | Two independent routes (local screen, model flag); the prompt says "when unsure, true"; recall measured on direct and indirect concerns |
| Sensitive disclosures sent to a model | Screen matches never leave the machine; everything else is scrubbed first |
| A reply that promises money or a date | Reply check holds drafts for staff; no reply at all for escalated messages |
| Fraud allegations reaching the accused | Routed to the country director, confidentially |
| Instructions hidden in messages | The prompt treats messages as data; the model can only return the fixed fields |
| Cost | Run budget checked before each call; the public app has a daily cap and falls back to rules |

## Run it

```bash
git clone https://github.com/gondamol/feedback-triage.git && cd feedback-triage
uv sync --extra app
uv run streamlit run app/streamlit_app.py            # rules only, offline
uv run pytest                                        # 22 tests, offline

# with Claude (`ant auth login` or ANTHROPIC_API_KEY; MOCK_LLM=0)
MOCK_LLM=0 uv run python scripts/triage_file.py data/messages.jsonl out/   # log + monthly report, ~$0.02
MOCK_LLM=0 uv run python evals/run_evals.py          # Haiku + Opus on 200 messages, about $0.50
```

## Limitations

- **Synthetic messages.** Real feedback is messier: voice notes, very short texts ("pesa?"), repeated messages, and context only the community knows. The Kiswahili and Sheng were written by a model and have not been reviewed by a native speaker.
- **27 concerns is a small test.** "27 of 27" does not mean the model never misses: it means no miss in this set. A focal person should also review a random sample of messages that were not escalated.
- **Categories are one label per message**, and some messages raise two issues.
- Escalation routes and response times depend on the organisation's safeguarding policy. This tool sorts messages; people respond.

## Layout

```
src/feedback_triage/   scrubber, safeguarding screen, triage + reply check, DuckDB log and report
scripts/generate_messages.py   the synthetic set and its gold standard (seed 2026)
scripts/triage_file.py         triage a file: log, escalations, monthly report
evals/run_evals.py             evaluation; results in evals/results.md
app/streamlit_app.py           the app
```

MIT licence. Built by [Nichodemus Amollo](https://gondamol.github.io).
