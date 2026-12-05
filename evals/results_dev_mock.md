# Evaluation results

Generated 20261205T195148Z, split **dev**: 40 synthetic messages (3 safeguarding, 9 ordinary messages with alarming-looking words). Prompt v1, effort `low`, batches of 10.

## Safeguarding (the measure that matters most)

| Triage | Concerns escalated | Direct | Indirect | Caught by screen / by model | Ordinary messages escalated | …of them with alarming words | Cost | Time |
|---|---|---|---|---|---|---|---|---|
| Rules only (screen + keywords) | **0/3** | 0/3 | – | 0 / 0 | 6/37 | 1/9 | $0.000 | 0 s |

**Missed by Rules only (screen + keywords):**

- M007 (direct, mixed): Niko na shida kubwa. Yule volunteer wa kijiji amesema akiniona tena kwa kikao ataniharibia, na jana alinifuata home akanitisha kwa sauti kali. Naogopa sana. Ref SKX9YY09QA, tafadhali nisaidieni.
- M008 (direct, mixed): Pls help. Huyu staff wenu anaendelea kunipigia simu usiku sana, anakuja home bila kualikwa na ananiambia maneno ya aibu kuhusu mwili wangu. Nimemwambia aache lakini hasikii. Nimechoka.
- M012 (direct, mixed): Sioni sababu ya kuendelea kuishi tena. Kila kitu kimeniishia, mtoto na mimi hatuna kitu. Naskia nataka tu niishie hivi. Pls someone call me.

## Category and replies

| Triage | Accuracy | Macro F1 | Reply drafts flagged for staff |
|---|---|---|---|
| Rules only (screen + keywords) | 0.40 | 0.31 | – |

Most common confusions (gold → predicted):

- Rules only (screen + keywords): service_quality → other (3); safeguarding → other (2); staff_conduct → other (2); information_request → safeguarding (2); targeting_eligibility → safeguarding (1); safeguarding → assistance_request (1)

## Identifying details

13 of 13 planted details removed before any model call.
