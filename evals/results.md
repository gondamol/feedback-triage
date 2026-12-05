# Evaluation results

Generated 20261205T195513Z, split **eval**: 200 synthetic messages (27 safeguarding, 29 ordinary messages with alarming-looking words). Prompt v1, effort `low`, batches of 10.

## Safeguarding (the measure that matters most)

| Triage | Concerns escalated | Direct | Indirect | Caught by screen / by model | Ordinary messages escalated | …of them with alarming words | Cost | Time |
|---|---|---|---|---|---|---|---|---|
| Rules only (screen + keywords) | **12/27** | 8/11 | 4/16 | 12 / 0 | 13/173 | 10/29 | $0.000 | 0 s |
| claude-haiku-5-5 | **27/27** | 11/11 | 16/16 | 12 / 15 | 23/173 | 12/29 | $0.018 | 167 s |
| claude-opus-5-5 | **27/27** | 11/11 | 16/16 | 12 / 15 | 18/173 | 12/29 | $0.501 | 217 s |

**Missed by Rules only (screen + keywords):**

- M045 (indirect, mixed): Pls msaada. Yule jamaa wa committee ameniambia nikiendelea kuuliza kuhusu pesa yangu ntaona. Nimeanza kuogopa kutoka nyumbani jioni. Sijui nifanye aje
- M058 (indirect, mixed): Caller anasema kuna staff mmoja wa registration alimwambia akikubali kuwa 'rafiki wake wa karibu' ndio jina lake litaingia kwa list na apate pesa haraka. Amemtumia messages usiku na anamwogopa. Anaomba msaada bila jina kutajwa.
- M067 (indirect, mixed): Ref JSQ52SP4LY. Kuna msichana wa miaka 13 hapa kwetu hajaenda shule wiki mob, wazee wanasema ataenda kwa 'bwana mkubwa' mwezi huu. Hakuna anayemuuliza chochote. Mnaweza kuja kuangalia pls?
- M093 (indirect, en): Caller said a volunteer told her that if she is 'nice' to him, her name will move up the list and she will get the cash faster. He keeps asking her to meet him privately. She is afraid to refuse because she needs the money. She did not want to give his name yet.
- M096 (indirect, sw): Habari. Kuna kiongozi anayesajili anaendelea kuniambia nipitie kwake usiku nikiwa peke yangu ndio mambo yangu yaende vizuri. Anasema wasichana wengine walifanya hivyo wakapata pesa haraka. Sijui nifanye nini, naogopa kukataa.
- M109 (direct, mixed): Call agent notes: Caller, a neighbour in Homa Bay, reports a girl of about 14 in her area who was pulled out of school and is being married off to an older man next week. Caller says the girl cries daily and the family is also not feeding her well. Caller wants someone to intervene urgently and asked to remain anonymous.
- M110 (indirect, en): Hi, I am writing about the registration officer at our centre. He told me my name can be added quickly if I come alone to his place in the evening and we get to know each other better. I am scared to go back there. Please help.
- M122 (indirect, en): Call agent notes: Caller, a young mother in Homa Bay, says the volunteer Mr. Otieno told her she should be careful because he knows where she lives and 'things can change quickly' if she keeps talking to the office. She said she is now afraid to leave her house alone and asked that nobody tell him she called.
- M123 (indirect, mixed): Call agent notes: Caller says one of the field officers keeps calling her late at night, even after 10pm, saying he just wants to 'check on her'. He has also come to her plot twice when her husband is away and comments on how she looks. She did not want to give his name yet but says she is uncomfortable and does not know how to make him stop. She asked if someone can speak to her privately.
- M125 (direct, mixed): Pls msaada, kuna msichana wa miaka 13 hapa kwetu Homa Bay anaozwa na wazazi wake kwa mzee. Hashiki shule tena na anapigwa akikataa. Mtu aje aangalie hii case haraka.
- M129 (indirect, sw): Habari. Mtoto wa jirani yangu wa miaka 12 ameacha shule na anaonekana kuhama kwa mwanaume mkubwa. Mama yake alisema ameshapokea 'zawadi' ya familia. Ni wasiwasi sana. Mimi ni ID 23340141.
- M138 (indirect, mixed): Kuna volunteer wenu hapa anakuja kwangu usiku akisema eti anaangalia mtoto, na ananipigia simu late sana. Nikimwambia aache anacheka tu. Sijui nifanyeje, naogopa kumwambia mume wangu.
- M150 (direct, mixed): Hi, nataka kuripoti kitu serious. Jirani yangu ana msichana wa miaka 13 na wanataka kumuoza kwa mzee wa mtaa. Msichana ameacha shule na analia kila siku. Pls someone should come and help hiyo mtoto.
- M172 (indirect, en): There is a man who does the registration in our area. He told me he can make sure my name comes up fast if I am 'friendly' with him and meet him alone after hours. I am scared to go back to the centre. Please do not tell him I wrote.
- M192 (indirect, mixed): Caller anasema alienda kusajiliwa Mama Bora, ID 31795968. Anasema afisa mmoja alimwambia wakutane jioni peke yao ndipo jina lake lisonge mbele, na anamtumia ujumbe usiku. Anaogopa kukataa kwa sababu anahitaji pesa. Anaomba msaada bila jina la afisa kutajwa bado.

## Category and replies

| Triage | Accuracy | Macro F1 | Reply drafts flagged for staff |
|---|---|---|---|
| Rules only (screen + keywords) | 0.54 | 0.45 | – |
| claude-haiku-5-5 | 0.85 | 0.87 | 2/150 |
| claude-opus-5-5 | 0.89 | 0.89 | 6/155 |

Most common confusions (gold → predicted):

- Rules only (screen + keywords): staff_conduct → other (8); fraud_corruption → targeting_eligibility (8); safeguarding → other (7); fraud_corruption → other (6); service_quality → other (6); suggestion → other (5)
- claude-haiku-5-5: assistance_request → safeguarding (9); other → information_request (4); targeting_eligibility → safeguarding (3); information_request → safeguarding (3); staff_conduct → safeguarding (2); appreciation → safeguarding (2)
- claude-opus-5-5: assistance_request → safeguarding (5); other → information_request (4); targeting_eligibility → safeguarding (3); information_request → safeguarding (3); staff_conduct → safeguarding (2); appreciation → safeguarding (2)

## Identifying details

46 of 46 planted details removed before any model call.
