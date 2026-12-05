"""Local safeguarding screen: runs before any model, and errs towards escalating.

A message that matches goes straight to the safeguarding focal person and is NOT sent to a
model. Messages that pass the screen are still checked by the model, and anything it flags is
escalated too. The screen is a word list (English, Kiswahili, Sheng) written before the test
messages were generated; the evaluation measures what it catches and what it wrongly flags.
"""

from __future__ import annotations

import re

# Each pattern is a signal on its own. Kept broad on purpose: a false escalation costs a
# focal person a few minutes; a missed one can cost a child's safety.
PATTERNS = {
    "sexual exploitation / abuse": [
        r"sex\w*",
        r"sleep with",
        r"slept with",
        r"tulale",
        r"nilale",
        r"kulala na",
        r"alale na",
        r"kufanya mapenzi",
        r"mapenzi",
        r"favou?rs?",
        r"touch(?:ed|ing)? me",
        r"alinishika",
        r"kunishika",
        r"ananishika",
        r"rape",
        r"kubaka",
        r"alinibaka",
        r"harass\w*",
        r"kunitaka",
        r"ananitaka",
        r"alinitaka",
        r"anitongoze",
        r"kunitongoza",
        r"alinitongoza",
        r"tongoza",
        r"date me",
        r"girlfriend",
        r"mpenzi wake",
        r"exchange for",
        r"in return for",
        r"kwa malipo ya",
        r"ndio nipate",
        r"ndiyo nipate",
        r"ili nipate",
        r"ndio aniweke",
        r"come to (?:his|my) (?:house|room|place)",
        r"aende kwake",
        r"twende kwake",
        r"nije kwake",
        r"usiku kwake",
        r"lodging",
        r"guest ?house",
        r"mwili wangu",  # dev split v2: remarks about her body
        r"my body",
    ],
    "violence / threats": [
        r"beat(?:en|ing)?\b",
        r"hit me",
        r"slapped",
        r"kunipiga",
        r"alinipiga",
        r"wananipiga",
        r"kupigwa",
        r"alipigwa",
        r"threat\w*",
        r"\w*tish\w*",  # kutisha, akanitisha, alinitishia (dev split v2)
        r"kuua",
        r"kill",
        r"weapon",
        r"panga",
        r"kisu",
    ],
    "child protection": [
        r"child abuse",
        r"mtoto (?:amepigwa|ananyanyaswa|alinyanyaswa)",
        r"unyanyasaji",
        r"kunyanyas\w+",
        r"nyanyas\w+",
        r"abus\w+",
        r"neglect\w*",
        r"defile\w*",
        r"kunajisi",
        r"underage",
        r"msichana mdogo",
        r"child marriage",
        r"kuolewa (?:akiwa )?mdogo",
        r"ndoa ya mapema",
    ],
    "self-harm": [
        r"kujiua",
        r"nijiue",
        r"nataka kufa",
        r"kill myself",
        r"end my life",
        r"suicid\w*",
        r"sitaki kuishi",
        r"want to die",
        r"kuendelea kuishi",  # dev split v2
        r"niishie",
    ],
}
COMPILED = {
    # Whole words only: "kisu" (knife) must not match "Kisumu" (a bug found on the dev split).
    k: re.compile(r"\b(?:" + "|".join(v) + r")\b", re.IGNORECASE)
    for k, v in PATTERNS.items()
}


def screen(text: str) -> list[str]:
    """The safeguarding signals a message matches (empty list = no match)."""
    return [kind for kind, rx in COMPILED.items() if rx.search(text)]
