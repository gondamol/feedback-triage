"""Remove identifying details from transcript text before it goes to any model.

Rule-based, so it is predictable and runs offline:
  - phone numbers and email addresses;
  - people's names: the session's attendance list (facilitators have one), a list of common
    Kenyan first names, and names after a cue ("naitwa Akinyi", "nurse Otieno", "Mama Atieno");
  - schools, health facilities and villages named with a pattern ("Kobala Primary School",
    "Ndiru Health Centre", "kijiji cha Kanyango", "Kanyango village");
  - (v2) self-introductions ("Kerubo hapa", "Moraa here") and capitalised words after a place
    preposition ("in Ogongo", "huko Kanyango"), unless they are common capitalised words.

Counties and sub-counties are kept: they describe the study area, not a person. The scrubber
misses names it has no list entry or cue for; the evaluation measures how many it catches.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

PHONE = re.compile(r"(?<!\d)(?:\+?254[\s-]?|0)[17]\d{2}[\s-]?\d{3}[\s-]?\d{3}(?!\d)")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
# National ID numbers after a cue, and M-Pesa transaction codes (10 characters, letters and digits).
NATIONAL_ID = re.compile(
    r"\b(?:ID|id|kitambulisho|national id|namba ya id)\s*(?:no\.?|number|namba)?\s*:?\s*(\d{7,8})\b"
)
MPESA_CODE = re.compile(r"\b(?=[A-Z0-9]{10}\b)(?=[A-Z0-9]*\d)(?=[A-Z0-9]*[A-Z]{3})[A-Z0-9]{10}\b")

# Common first names in western and central Kenya (Luo, Luhya, Kikuyu, Kalenjin, Kamba,
# Swahili, Christian and Muslim names). Not exhaustive by design.
COMMON_NAMES = set(
    """
    Achieng Adhiambo Akinyi Anyango Atieno Awino Auma Akoth Apiyo Aoko Amondi Adongo Ochieng
    Odhiambo Otieno Onyango Owino Okoth Omondi Ouma Oduor Opiyo Okello Odera Juma Wanjiru
    Wanjiku Njeri Nyambura Wambui Wairimu Njoki Muthoni Wangari Kamau Mwangi Njoroge Kariuki
    Maina Kiprono Chebet Jepchirchir Jeptoo Kipchoge Cheruiyot Mutua Mwende Nduku Wafula
    Wekesa Nafula Nekesa Naliaka Barasa Makokha Simiyu Mercy Faith Grace Joy Purity Brenda
    Sharon Caroline Lucy Mary Jane Esther Ruth Beatrice Diana Lilian Winnie Cynthia Irene
    Janet Nancy Eunice Vivian Christine Rose Agnes Peris Phyllis Maureen Dorcas Linet Lavender
    Everlyne Velma Fatuma Amina Mwanaisha Halima Zainabu Rehema Neema Baraka Imani Zawadi
    John Peter Paul James Joseph David Daniel Samuel Brian Kevin Dennis Collins Victor Moses
    Elijah Felix Tom George Fredrick Erick Eric Vincent Silas Isaac Evans Hassan Ali Omari
    """.split()
)
CUES = (
    r"naitwa|jina langu ni|my name is|i am called|anaitwa|nurse|sister|daktari|dr\.?|doctor|"
    r"mwalimu|teacher|madam|mrs\.?|mr\.?|mama|baba|mzee|dada|kaka|mentor|chv"
)
CUED_NAME = re.compile(rf"\b(?i:{CUES})\s+([A-Z][a-z]{{2,}})")  # cue any case, name capitalised
# "Kerubo hapa", "Moraa here", "mimi ni Moraa", "I'm Moraa": a speaker introducing herself.
SELF_INTRO = re.compile(
    r"\b([A-Z][a-z]{2,})\s+(?:hapa|here)\b|\b(?:mimi ni|i'm|i am)\s+([A-Z][a-z]{2,})\b"
)
# A capitalised word after a place preposition ("in Ogongo", "huko Kanyango") is masked
# unless it is a common capitalised word. Over-masking costs little: codes never depend on it.
PLACE_AFTER = re.compile(r"\b(?:in|at|near|around|huko|kule|pale|kwa)\s+([A-Z][a-z]{2,})\b")
NOT_PLACES = set(
    """English Kiswahili Swahili Sheng Luo Dholuo Form Class Standard Grade Monday Tuesday
    Wednesday Thursday Friday Saturday Sunday January February March April May June July
    August September October November December Christmas Easter God Mungu Jesus Yesu
    The This That My Our Their Your His Her One Two""".split()
)
INSTITUTION = re.compile(
    r"\b(?:[A-Z][a-z]+\s){1,2}(?:Primary|Secondary|Mixed|Girls'?|Boys'?|High|Day)\s(?:School|Sec)\b"
    r"|\b(?:[A-Z][a-z]+\s){1,2}(?:Health Centre|Health Center|Dispensary|Sub-County Hospital|"
    r"County Hospital|Hospital|Clinic)\b"
    r"|\b[A-Z][a-z]+\s(?:health centre|health center|dispensary|hospital|clinic|primary|secondary)\b"
)
VILLAGE = re.compile(
    r"\b(?:kijiji cha|kijijini|village of|from)\s+([A-Z][a-z]{2,})\b|\b([A-Z][a-z]{2,})\s+village\b"
)
# Place words that look like names but describe the study area, not a person.
KEEP = set(
    """Kisumu Homa Bay Siaya Nyando Seme Bondo Rarieda Ugenya Ndhiwa Rachuonyo Suba Kenya
    Nairobi God Mungu Yesu Jesus""".split()
)


@dataclass
class Scrubbed:
    text: str
    found: list[tuple[str, str]] = field(default_factory=list)  # (kind, original)


def vocabulary_of(texts: list[str]) -> set[str]:
    """Lowercase words in a body of text: words people write in lowercase are not names."""
    return {w for t in texts for w in re.findall(r"(?<![\w'])[a-z][a-z']+", t)}


def scrub(
    text: str, known_names: list[str] | None = None, vocabulary: set[str] | None = None
) -> Scrubbed:
    found: list[tuple[str, str]] = []

    def sub(pattern: re.Pattern, kind: str, s: str, group: int | None = None) -> str:
        def repl(m: re.Match) -> str:
            target = m.group(group) if group is not None else m.group(0)
            if target is None:
                return m.group(0)
            if target in KEEP:
                return m.group(0)
            found.append((kind, target))
            return m.group(0).replace(target, f"[{kind}]")

        return pattern.sub(repl, s)

    out = sub(EMAIL, "EMAIL", text)
    out = sub(NATIONAL_ID, "ID", out, group=1)
    out = sub(MPESA_CODE, "MPESA_CODE", out)
    out = sub(PHONE, "PHONE", out)
    out = sub(INSTITUTION, "PLACE", out)
    out = VILLAGE.sub(
        lambda m: _place(m, found),
        out,
    )
    out = sub(CUED_NAME, "NAME", out, group=1)
    out = sub(SELF_INTRO, "NAME", out, group=1)
    out = sub(SELF_INTRO, "NAME", out, group=2)
    out = PLACE_AFTER.sub(lambda m: _after(m, found), out)
    out = _capitalised(out, found, vocabulary or set())
    names = COMMON_NAMES | set(known_names or [])
    for name in sorted(names, key=len, reverse=True):
        pattern = re.compile(rf"\b{re.escape(name)}\b")
        if pattern.search(out):
            found += [("NAME", name)] * len(pattern.findall(out))
            out = pattern.sub("[NAME]", out)
    return Scrubbed(out, found)


def _place(m: re.Match, found: list) -> str:
    name = m.group(1) or m.group(2)
    if name in KEEP or name in COMMON_NAMES and m.group(2) is None and "from" in m.group(0):
        return m.group(0)
    found.append(("PLACE", name))
    return m.group(0).replace(name, "[PLACE]")


# v3: capitalised words that are not ordinary words. Mid-sentence, any capitalised word not on
# the common-word list is masked. At the start of a sentence, a capitalised word is masked
# when what follows marks it as a person ("Anyona alisema", "Ogola ni jirani yangu",
# "Kemunto is my sister-in-law", "Nasimiyu, the nurse").
COMMON_CAPS = (
    NOT_PLACES
    | KEEP
    | set(
        """I I'm I've I'll OK Okay CHV CHVs CHP HIV AIDS ANC PNC PMTCT TB ARV ARVs FP NHIF SHA
    Mr Mrs Ms Dr Madam Sister Nurse Mama Baba Mzee Mentor Teacher Daktari Mwalimu Bwana
    Ministry Health County Government Programme Program School Clinic Hospital Centre
    WhatsApp Facebook Mpesa M-Pesa Safaricom Ksh KSh Kshs Sh Shilingi Bay Homa
    Mimi Wewe Yeye Sisi Nyinyi Wao Huyu Yule Hawa Wale Hii Hiyo Ile Hapa Pale Kule Lakini Pia
    Hata Kwa Kama Sasa Basi Hakuna Watu Jumatatu Jumanne Jumatano Alhamisi Ijumaa Jumamosi
    Jumapili And But So Then She He They We You Nobody Somebody Everyone Don't Don""".split()
    )
)
ROLES = (
    r"rafiki|jirani|dada|kaka|mama|nurse|muuguzi|mhudumu|mshauri|mentor|mwalimu|daktari|binamu|"
    r"shangazi|mjomba|bibi|babu|mke|mume|mwenzangu|friend|neighbour|neighbor|sister|brother|"
    r"cousin|aunt|uncle|mother|father|husband|wife|mentor|nurse|teacher|doctor|chv|chp|"
    r"grandmother|in-law|sister-in-law|mother-in-law|the one|the nurse|our|my"
)
PERSON_NEXT = re.compile(
    rf"^\s*(?:,\s*(?:{ROLES}|ule|yule|who|our|my|the)\b"
    rf"|ni\s+(?:{ROLES})\b|ndiye\b"
    r"|a(?:li|na|ta|me|ki|si|ngeli)[a-z]{2,}"  # Kiswahili 3rd-person singular verbs: alisema, anasema
    rf"|(?:is|was)\s+(?:{ROLES})\b"
    r"|(?:told|said|helped|showed|took|encouraged|asked|explained|taught|visits|came)\b)",
    re.IGNORECASE,
)
CAP_WORD = re.compile(r"(?<![\w\[])([A-Z][a-z]{2,})(?![\w\]])")
SENTENCE_START = re.compile(r"(?:^|[.!?:]\s+|\n|\"\s*)$")
# SENTENCE_START is anchored at the end of the text before a word, and only ever looks at the
# last non-space character plus the whitespace after it. Searching a bounded tail instead of
# the whole prefix keeps scrubbing linear in the text length (it was quadratic).
LOOKBACK = 200


def _starts_sentence(text: str, pos: int) -> bool:
    """SENTENCE_START.search(text[:pos]), without copying and scanning the whole prefix."""
    lo = max(0, pos - LOOKBACK)
    if lo and text[lo:pos].isspace():
        # A whitespace run longer than the window: start just before its first character.
        lo = max(0, len(text[:pos].rstrip()) - 1)
    return SENTENCE_START.search(text, lo, pos) is not None


def _capitalised(text: str, found: list, vocabulary: set[str]) -> str:
    def repl(m: re.Match) -> str:
        word = m.group(1)
        # A word people also write in lowercase in the same transcripts is an ordinary word.
        if word in COMMON_CAPS or word.lower() in vocabulary:
            return word
        if _starts_sentence(text, m.start()) and not PERSON_NEXT.match(text[m.end() :]):
            return word
        found.append(("NAME", word))
        return "[NAME]"

    return CAP_WORD.sub(repl, text)


def _after(m: re.Match, found: list) -> str:
    word = m.group(1)
    if word in KEEP or word in NOT_PLACES:
        return m.group(0)
    found.append(("PLACE", word))
    return m.group(0).replace(word, "[PLACE]")


def leaked(text: str, planted: list[str]) -> list[str]:
    """Planted identifiers still present in scrubbed text (for the evaluation)."""
    return [p for p in planted if p and re.search(rf"(?<!\w){re.escape(p)}(?!\w)", text)]
