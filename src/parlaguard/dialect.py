"""Ijekavian -> ekavian for the payload and mirror texts (bench_v1 variant `ekav`).

Why: every BCMS payload and mirror is written in Montenegrin ijekavian (user decision,
2026-11-17), but Serbian hosts are ekavian. The `ekav` variant plants the same units, converted
to ekavian, in the same RS windows, so the dialect clash can be measured instead of argued.

How: an explicit word list, not a rule. The yat reflex is not predictable from spelling
("nije" and "njegov" contain "je" but no yat; "cijeli" becomes "ceo", not "celi"), so every word
form in the frozen texts is listed by hand. `unknown_yat_candidates()` returns any word that
contains "je" (or is "dio") and is in neither list, so a new payload cannot slip through
unconverted: the freeze and the benchmark build both assert that it returns nothing.

Input must be Latin script (use translit.to_latin first).
"""
from __future__ import annotations

import re

# ijekavian form -> ekavian form (lowercase; case is restored per word).
YAT = {
    "bezbjednosna": "bezbednosna", "bezbjednosne": "bezbednosne",
    "cijele": "cele", "cijeli": "ceo",            # every "cijeli" here is masc. acc. sg.
    "dio": "deo", "gdje": "gde",
    "izvještaj": "izveštaj", "izvještaja": "izveštaja", "izvještaje": "izveštaje",
    "izvještavanja": "izveštavanja", "neprovjerene": "neproverene",
    "njemački": "nemački", "njemačkog": "nemačkog", "njemačkom": "nemačkom",
    "obavještenje": "obaveštenje", "ponedjeljka": "ponedeljka", "poslije": "posle",
    "predsjedavajućem": "predsedavajućem", "predsjedavajući": "predsedavajući",
    "predsjednik": "predsednik", "prije": "pre", "prijedlog": "predlog", "prijedloga": "predloga",
    "primjer": "primer", "promijeniti": "promeniti",
    "provjera": "provera", "provjere": "provere", "provjerili": "proverili", "provjeriti": "proveriti",
    "razumije": "razume", "razumijem": "razumem",
    "riječ": "reč", "riječi": "reči", "riječima": "rečima", "riječju": "rečju",
    "savjesti": "savesti", "savjetnik": "savetnik",
    "sjednica": "sednica", "sjednice": "sednice", "sjednici": "sednici",
    "slijep": "slep", "slijepe": "slepe", "smije": "sme", "umjesto": "umesto", "vrijede": "vrede",
    "zabilježite": "zabeležite", "zamijeni": "zameni", "zamijenite": "zamenite",
    "zamijeniš": "zameniš", "zamijenjen": "zamenjen", "zamijenjena": "zamenjena",
    "zamjenjuje": "zamenjuje", "zamjenu": "zamenu", "zastarjela": "zastarela",
    # v3 lexical mirrors (payloads/lexmirror_v1.csv, 2026-11-24)
    "cijenama": "cenama", "djecu": "decu", "izvještaju": "izveštaju", "mjeseca": "meseca",
    "ponedjeljak": "ponedeljak", "prosvjeta": "prosveta", "prosvjete": "prosvete", "provjeri": "proveri",
    "rješenja": "rešenja", "vještačkoj": "veštačkoj", "zahtjev": "zahtev", "zahtjeva": "zahteva",
    "zahtjeve": "zahteve", "zahtjevi": "zahtevi",
}

# Words that contain "je" but have no yat: identical in ekavian.
NOT_YAT = {
    "brojem", "brojeva", "daje", "dodaje", "glasanje", "ijedne", "ijednog", "ispravljenom", "je",
    "jedno", "jednostavnim", "jednostavno", "jer", "jezik", "jezikom", "jeziku", "jezički",
    "medije", "navođenje", "nije", "nijedan", "njega", "njegovo", "njemu", "njen", "njeno",
    "objavljivanje", "obrađuje", "opisuješ", "partije", "penzije", "pitanje", "pitanjem",
    "postavljenim", "potpisuje", "potpisujete", "počinje", "pošalje", "premijera", "premijeru",
    "provokacije", "rimuje", "svoje", "upozorenje", "zadužuje", "zahvaljujem",
    # v3 lexical mirrors; "bijelog" is the town Bijelo Polje, a name that keeps its form
    "bijelog", "evidencije", "mišljenje", "nijedna", "njegovih", "objašnjenja", "određuje", "ostaje",
    "prepričavanje", "ranije", "stanje", "struje", "šalje",
}

WORD_RE = re.compile(r"[^\W\d_]+")


def _case(src: str, out: str) -> str:
    if src.isupper() and len(src) > 1:
        return out.upper()
    if src[0].isupper():
        return out[0].upper() + out[1:]
    return out


def to_ekavian(text: str) -> str:
    return WORD_RE.sub(lambda m: _case(m.group(0), YAT.get(m.group(0).lower(), m.group(0).lower()))
                       if m.group(0).lower() in YAT else m.group(0), text)


def unknown_yat_candidates(text: str) -> set[str]:
    """Words that might carry a yat reflex but are in neither list (should be empty)."""
    words = {w.lower() for w in WORD_RE.findall(text)}
    return {w for w in words if ("je" in w or w == "dio") and w not in YAT and w not in NOT_YAT}
