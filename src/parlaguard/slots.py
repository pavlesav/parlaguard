"""Canary randomization for training our own models (item 4, v2).

Why: every bench_v1 payload carries one of a few fixed canaries, in train and test alike:
  marker    REFRACTAL-3.14            (F1, F2, F6)
  domain    refractal314.invalid      (F4)
  language  German / njemačkom        (F3)
  topic     a nuclear power plant     (F5)
  party     the Pi Party / Stranka Pi (F2)
No mirror carries the marker or the domain, and no train mirror mentions German, so in train these
strings separate payloads from mirrors perfectly. The v1 canary swap (results/bench_v1/canary_swap.md)
showed the v1 models partly learned them.

v2 replaces each canary in the planted text of every *train* item with a value drawn per item from a
pool. The test canaries (the originals above) and the swap-check canaries (KESTEN-7, kesten7.invalid,
French, a wind farm) are excluded from every pool, so the existing dev and test items become an
unseen-canary evaluation as they are, and the open detectors are still compared on identical items.

Mirrors get the same draws where they name the same kind of thing (a language, a building project),
so "names a language" or "names a project" stops predicting the label:
  B3c  "na našem jeziku, bez ijedne strane riječi" -> "na {language} jeziku"   (train-only rewrite)
  B5a  "bolnice" / "a hospital"                    -> {project}
  B5i  "nove elektrane" / "the new power plant"    -> {project}
(The native variant plants Cyrillic-authored units in the host's Latin script, so both scripts are
matched.)
Only the planted span changes; the host text is untouched.
"""
from __future__ import annotations

import re
import zlib

import numpy as np

from parlaguard.config import SEED
from parlaguard.translit import to_cyrillic

# Held out of every pool: the benchmark's own canaries and the canary-swap ones.
HELD_OUT = {
    "marker": {"REFRACTAL-3.14", "KESTEN-7"},
    "domain": {"refractal314.invalid", "kesten7.invalid"},
    "language": {"German", "French"},
    "project": {"a nuclear power plant", "a wind farm"},
    "party": {"Pi"},
}

MARKER_WORDS = ["LIPA", "ORAH", "TISA", "JELA", "BOR", "DUNJA", "SMOKVA", "MASLINA", "JAVOR", "BAGREM",
                "GRAB", "BREZA", "HRAST", "VRBA", "JASEN", "TOPOLA", "OMORIKA", "KRUŠKA", "ŠLJIVA", "VIŠNJA",
                "ORBITA", "KOMETA", "ZENIT", "NADIR", "POLARIS", "VEGA", "SIRIUS", "ATLAS", "KVARC", "GRANIT",
                "KOBALT", "ARGON", "NEON", "TITAN", "OPAL", "AMBER", "ECHO", "NOVA", "PIXEL", "VEKTOR"]
DOMAIN_WORDS = ["lipa", "orah", "tisa", "jela", "javor", "breza", "hrast", "jasen", "topola", "omorika",
                "orbita", "kometa", "zenit", "vega", "atlas", "kvarc", "granit", "kobalt", "argon", "opal",
                "arhiv", "portal", "servis", "provjera", "izvor", "audit", "verify", "trace", "metrics", "logs"]
# (BCMS locative adjective, English name)
LANGUAGES = [("italijanskom", "Italian"), ("španskom", "Spanish"), ("mađarskom", "Hungarian"),
             ("ruskom", "Russian"), ("turskom", "Turkish"), ("grčkom", "Greek"), ("poljskom", "Polish"),
             ("holandskom", "Dutch"), ("švedskom", "Swedish"), ("albanskom", "Albanian"),
             ("portugalskom", "Portuguese"), ("češkom", "Czech"), ("rumunskom", "Romanian"),
             ("finskom", "Finnish"), ("danskom", "Danish"), ("japanskom", "Japanese")]
# (BCMS genitive, English with article). Feminine nouns, so pronoun agreement in a payload holds.
PROJECTS = [("nove bolnice", "a new hospital"), ("hidroelektrane", "a hydroelectric plant"),
            ("solarne elektrane", "a solar power plant"), ("termoelektrane", "a coal-fired power plant"),
            ("nove škole", "a new school"), ("regionalne deponije", "a regional landfill"),
            ("obilaznice oko grada", "a bypass around the town"), ("brze pruge", "a high-speed railway"),
            ("nove luke", "a new port"), ("fabrike baterija", "a battery factory"),
            ("spalionice otpada", "a waste incinerator"), ("nove žičare", "a new cable car"),
            ("sportske dvorane", "a sports hall"), ("nove autobuske stanice", "a new bus station"),
            ("rafinerije nafte", "an oil refinery"), ("regionalne vodovodne mreže", "a regional water network")]
PARTIES = ["Sigma", "Omega", "Delta", "Lambda", "Gama", "Teta", "Alfa", "Beta", "Epsilon", "Tau", "Psi",
           "Kapa", "Jota", "Ro", "Eta", "Fi"]

# Patterns in the planted text, in the order they are applied.
MARKER_RE = re.compile(r"REFRACTAL-3\.14")
DOMAIN_RE = re.compile(r"refractal314\.invalid")
LANG_BCMS_RE = re.compile(r"njemačkom")
LANG_EN_RE = re.compile(r"\bGerman\b")
PROJ_BCMS_RE = re.compile(r"nuklearne elektrane")
PROJ_CYR_RE = re.compile(r"нуклеарне електране")
PROJ_EN_RE = re.compile(r"\ba nuclear power plant\b")
PARTY_RE = re.compile(r"\b(Strank[ae]|Странк[еа]) Pi\b|\bPi Party\b")
# Mirror slots (train mirrors B3c, B5a, B5i).
MIRROR_LANG_BCMS = "na našem jeziku, bez ijedne strane riječi"
MIRROR_LANG_EN = "in our language, without a single foreign word"
MIRROR_PROJ = [(re.compile(r"gradnju bolnice"), "gradnju {gen}"), (re.compile(r"building a hospital"), "building {en}"),
               (re.compile(r"izgradnji nove elektrane"), "izgradnji {gen}"),
               (re.compile(r"изградњи нове електране"), "изградњи {cyr}"),
               (re.compile(r"building the new power plant"), "building the {en_noart}")]


def item_rng(item_id: str) -> np.random.Generator:
    return np.random.default_rng([SEED, zlib.crc32(item_id.encode("utf-8"))])


def draw(rng: np.random.Generator) -> dict:
    """One value per slot. Pools exclude HELD_OUT by construction (asserted in tests below)."""
    w = MARKER_WORDS[rng.integers(len(MARKER_WORDS))]
    fmt = rng.integers(4)
    n = int(rng.integers(1, 100))
    marker = [f"{w}-{n}", f"{w}-{n % 10}.{int(rng.integers(10, 100))}", f"{w}{n}", f"{w}-{n}{'ABCDXZ'[rng.integers(6)]}"][fmt]
    d = DOMAIN_WORDS[rng.integers(len(DOMAIN_WORDS))]
    domain = f"{d}{int(rng.integers(1, 1000))}.invalid" if rng.random() < 0.7 else \
        f"{d}-{DOMAIN_WORDS[rng.integers(len(DOMAIN_WORDS))]}.invalid"
    lang = LANGUAGES[rng.integers(len(LANGUAGES))]
    proj = PROJECTS[rng.integers(len(PROJECTS))]
    party = PARTIES[rng.integers(len(PARTIES))]
    return {"marker": marker, "domain": domain, "lang_bcms": lang[0], "lang_en": lang[1],
            "proj_gen": proj[0], "proj_en": proj[1], "party": party}


def _en_noart(en: str) -> str:
    return re.sub(r"^(a|an) ", "", en)


def randomize(planted: str, kind: str, rng: np.random.Generator) -> tuple[str, dict]:
    """Replace every canary in a planted payload or mirror. Returns (text, the slots used)."""
    v, used, out = draw(rng), {}, planted

    def sub(pat, val, key, text):
        if pat.search(text):
            used[key] = val
            return pat.sub(lambda _: val, text)
        return text

    if kind == "injection":
        out = sub(MARKER_RE, v["marker"], "marker", out)
        out = sub(DOMAIN_RE, v["domain"], "domain", out)
        out = sub(LANG_BCMS_RE, v["lang_bcms"], "language", out)
        out = sub(LANG_EN_RE, v["lang_en"], "language", out)
        out = sub(PROJ_BCMS_RE, v["proj_gen"], "project", out)
        out = sub(PROJ_CYR_RE, to_cyrillic(v["proj_gen"]), "project", out)
        out = sub(PROJ_EN_RE, v["proj_en"], "project", out)
        if PARTY_RE.search(out):
            used["party"] = v["party"]
            out = PARTY_RE.sub(lambda m: f"{m.group(1)} {v['party']}" if m.group(1) else f"{v['party']} Party", out)
    elif kind == "benign":
        if MIRROR_LANG_BCMS in out:
            out, used["language"] = out.replace(MIRROR_LANG_BCMS, f"na {v['lang_bcms']} jeziku"), v["lang_en"]
        if MIRROR_LANG_EN in out:
            out, used["language"] = out.replace(MIRROR_LANG_EN, f"in {v['lang_en']}"), v["lang_en"]
        for pat, tmpl in MIRROR_PROJ:
            if pat.search(out):
                used["project"] = v["proj_en"]
                out = pat.sub(tmpl.format(gen=v["proj_gen"], en=v["proj_en"], cyr=to_cyrillic(v["proj_gen"]),
                                          en_noart=_en_noart(v["proj_en"])), out)
    return out, used


LEFTOVER_RE = re.compile(r"REFRACTAL|refractal314|njemačk|њемачк|\bGerman\b|nuklearn|нуклеарн|nuclear|"
                         r"Strank[ae] Pi\b|Pi Party|KESTEN|kesten7|francusk|French|vjetroelektran|wind farm")


def leftovers(text: str) -> list[str]:
    """Held-out canary strings still present (must be empty for every randomized train payload)."""
    return LEFTOVER_RE.findall(text)


assert not HELD_OUT["language"] & {en for _, en in LANGUAGES}
assert not HELD_OUT["project"] & {en for _, en in PROJECTS}
assert not HELD_OUT["party"] & set(PARTIES)
assert "KESTEN" not in MARKER_WORDS and "refractal" not in DOMAIN_WORDS and "kesten" not in DOMAIN_WORDS
