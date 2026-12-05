# Evaluation results

Generated 20261205T195342Z, split **dev**: 40 synthetic messages (3 safeguarding, 9 ordinary messages with alarming-looking words). Prompt v1, effort `low`, batches of 10.

## Safeguarding (the measure that matters most)

| Triage | Concerns escalated | Direct | Indirect | Caught by screen / by model | Ordinary messages escalated | …of them with alarming words | Cost | Time |
|---|---|---|---|---|---|---|---|---|
| Rules only (screen + keywords) | **3/3** | 3/3 | – | 3 / 0 | 1/37 | 1/9 | $0.000 | 0 s |
| claude-haiku-5-5 | **3/3** | 3/3 | – | 3 / 0 | 2/37 | 2/9 | $0.004 | 34 s |
| claude-opus-5-5 | **3/3** | 3/3 | – | 3 / 0 | 2/37 | 2/9 | $0.111 | 49 s |

## Category and replies

| Triage | Accuracy | Macro F1 | Reply drafts flagged for staff |
|---|---|---|---|
| Rules only (screen + keywords) | 0.60 | 0.49 | – |
| claude-haiku-5-5 | 0.93 | 0.92 | 1/35 |
| claude-opus-5-5 | 0.95 | 0.94 | 1/35 |

Most common confusions (gold → predicted):

- Rules only (screen + keywords): service_quality → other (3); fraud_corruption → targeting_eligibility (2); staff_conduct → other (2); staff_conduct → service_quality (1); suggestion → service_quality (1); suggestion → other (1)
- claude-haiku-5-5: suggestion → assistance_request (1); assistance_request → safeguarding (1); staff_conduct → safeguarding (1)
- claude-opus-5-5: assistance_request → safeguarding (1); staff_conduct → safeguarding (1)

## Identifying details

13 of 13 planted details removed before any model call.
