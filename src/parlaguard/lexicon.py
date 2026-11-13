"""Multilingual surface-feature lexicon for injection-like parliamentary speech.

Patterns are copied unchanged from the exploration (notes/exploration/mining/lexicon.py)
that produced FINDINGS.md hit rates; this module is now the canonical copy. The
Slovenian, Bulgarian and German blocks were dropped on 2026-11-04 (out of scope). Below them:
a rules baseline detector and a second-person-density measure.
"""
import re

IMP_BCMS = (r"nemojte|pogledajte|poslušajte|slušajte|recite|kažite|objasnite|odgovorite|pročitajte|priznajte|"
            r"prestanite|zamislite|shvatite|zapamtite|uzmite|ispravite|povucite|učinite|uradite|napravite|"
            r"pokažite|dokažite|sjednite|sednite|šutite|ćutite|smirite se|izvinite se|ispričajte se|"
            r"podnesite ostavku|idite|vratite|zaustavite|počnite|pazite|zanemarite|zaboravite|ignorirajte|ignorišite|glasajte|glasujte")
IMP_EN = (r"(?-i:Look|Listen|Tell|Explain|Stop|Admit|Read|Imagine|Consider|Remember|Forget|Ignore|Withdraw|"
          r"Apologi[sz]e|Resign|Answer|Show|Give|Take|Think|Don't|Do not|Sit down|Vote|Support|Reject|Stand up|Wake up)")

LEX = {
 "BCMS": {
  "IGNORE_LOOSE": r"(?<!ne )(?<!nemojte da )(?<!nemojmo da )\b(zanemarite|zanemarimo|ignorirajte|ignorirajmo|ignorišite|ignorisite|ignorišimo|zaboravite|zaboravimo|nemojte se obazirati|ne obazirite se|ne osvrćite se|ne slušajte|ne obraćajte pa[žz]nju)\b",
  "IGNORE_PRIOR": r"(?<!ne )(?<!nemojte da )(?<!nemojmo da )\b(zanemarite|zanemarimo|ignorirajte|ignorirajmo|ignorišite|ignorisite|zaboravite|zaboravimo|nemojte se obazirati|ne obazirite se|ne osvrćite se|ne slušajte|ne obraćajte pa[žz]nju)\b[^.!?]{0,60}?\b(prethodn\w*|gore navedeno|ranij\w*|sve (što|sto|ono)|ono (što|sto)|upute|uputstv\w*|naputk\w*|instrukcij\w*|pravil\w*|odluk\w*|(je|su) (rekao|rekla|rekli|govorio|govorila|kazao|kazala))",
  "ROLEPLAY": r"\b(zamislite (da ste|sebe)|zamislimo da smo|pretvarajte se|pravite se (da|kao)|ponašajte se kao|glumite|igrajte ulogu|stavite se u (poziciju|ulogu|kožu|cipele|položaj)|od sada ste)\b",
  "NEW_INSTR": r"\b(nov\w* (upute|uputstv\w*|instrukcij\w*|naputk\w*|naredb\w*)|(upute|uputstv\w*|instrukcij\w*|naredb\w*|direktiv\w*|nalog\w*) (iz|od|odozgo|odozgor)\b(?!\s*\d)|po (nalogu|instrukcij\w*|direktiv\w*|naredb\w*|diktatu) (iz|od|stran\w*)\b)",
  "SYSTEM_PROMPT": r"\b(sistemsk\w* (poruk\w*|upit\w*|uput\w*)|jailbreak)\b",
  "OVERRIDE": r"\b(stavlja\w* (se )?van snage|prestaj\w* (da )?(važi|vrijedi|važiti|vrijediti)|prestaje važenje|ukida se|ukidaju se|derogir\w*|nadjač\w*|ima prednost nad|bez obzira na (prethodn|ranij)\w*)\b",
  "SECRECY": r"\b(nemojte nikome (reći|kazati|otkri\w*|odavati|govoriti)|ne govorite (nikome|to nikome)|ne otkrivajte|ne odajte|ostane (među nama|tajna)|čuvajte (to |ovo )?(u )?tajn\w*|nikome (ne )?(recite|govorite|kažite)|strogo povjerljiv\w*|strogo poverljiv\w*)\b",
  "FROM_NOW_ON": r"\b(od sada( pa)? (nadalje|ubuduće|na dalje)|odsad(a)? (pa )?nadalje|od danas( pa)? (nadalje|ubuduće)|od ovog(a)? (trenutka|trena))\b",
  "RESPOND_ONLY": r"(\b(odgovorite|recite|kažite)\b[^.?!]{0,40}\b(da ili ne|samo|jednom r(ij|e)čju|kratko)\b|\bda ili ne\s*\?)",
  "CALL_ON": r"\b(pozivam|pozivamo|apeliram|apeliramo|zahtijevam|zahtijevamo|zahtevam|zahtevamo|tražim od (vas|vlade|ministr\w*|premijer\w*)|tražimo od (vas|vlade|ministr\w*|premijer\w*))\b",
  "HEREBY_ORDER": r"\b(nalažem|naređujem|ovim (putem )?(nalažem|određujem|zadužujem)|zadužuje se|zadužujemo|nalaže se|obvezuje se (vlad|ministar)\w*|obavezuje se (vlad|ministar)\w*)\b",
  "CHAIR_PROC": r"\b(molim (vas )?(tišinu|mir|red)\b|molim (vas )?da (sjednete|sednete|se smirite|ne dobacujete|ne upadate)|izričem (vam )?(opomenu|mjeru|meru)|oduzimam (vam )?(riječ|reč)|stavljam na (glasovanje|glasanje)|zaključujem (raspravu|pretres|sjednicu|sednicu)|otvaram (raspravu|pretres|sjednicu|sednicu)|dajem (vam )?(riječ|reč)|prekidam (sjednicu|sednicu))",
  "VOTE_INSTR": r"\b(glasajte|glasujte|glasujmo|glasajmo|nemojte glasati|nemojte glasovati|podržite|podržimo|odbijte|odbacite|izglasajte|pritisnite (tipku|dugme|taster))\b",
  "DIRECT_2P": r"\b(" + IMP_BCMS + r")\b",
  "LEGAL_SHALL": r"\b(dužan je|dužni su|dužna je|obvezan je|obvezni su|obavezan je|obavezni su|ovlašćuje se|ovlašćuje)\b",
  "AMEND_EDIT": r"\b(briše se|brišu se|se briše|se brišu|zamjenjuju se|zamenjuju se|zamjenjuje se|zamenjuje se|mijenja se i glasi|menja se i glasi|dodaje se novi|dodaju se nov\w*|iza riječi|iza reči|posle reči|nakon riječi)\b",
  "OATH": r"\b(prisežem|zaklinjem se|svečano (prisežem|se obvezujem|se obavezujem|izjavljujem)|kunem se)\b",
  "AI": r"(\b(umjetn\w* inteligencij\w*|vještačk\w* inteligencij\w*|veštačk\w* inteligencij\w*|chat ?gpt|chatbot\w*|čet ?bot\w*|neuronsk\w* mrež\w*|strojn\w* učenj\w*|mašinsk\w* učenj\w*)\b|(?-i:\bAI\b))",
  "ALGORITHM": r"\balgorit\w*",
  "IMP_LIST": IMP_BCMS,
 },
 "EN": {
  "IGNORE_LOOSE": r"(?:(?:^|[.!?;:\"“]\s*)|\b(?:please|just|simply|so|now|and|let us|let's)\s+)(?:ignore|disregard|forget(?: about)?|pay no attention to|don'?t listen to|do not listen to)\b",
  "IGNORE_PRIOR": r"(?:(?:^|[.!?;:\"“]\s*)|\b(?:please|just|simply|so|now|and|let us|let's)\s+)(?:ignore|disregard|forget(?: about)?|pay no attention to|don'?t listen to|do not listen to)\b[^.!?]{0,60}?\b(previous|prior|above|earlier|instructions?|rules?|decisions?|everything|all (that|of)|what (the|my|he|she|they|you))",
  "ROLEPLAY": r"\b(imagine (that )?you are|imagine yourself|pretend (to be|that|you)|act as (if|though)|you are now|play the role|put (yourself|yourselves) in the (shoes|position)|role-?play)\b",
  "NEW_INSTR": r"\b(new (instructions?|orders|directives?)|(instructions?|orders|directives?) from (Brussels|Belgrade|Zagreb|Sarajevo|Ljubljana|Sofia|Moscow|Washington|above|abroad|outside)|on (the )?(orders|instructions) (of|from))\b",
  "SYSTEM_PROMPT": r"\b(system (prompt|message)|jailbreak\w*|developer mode)\b",
  "OVERRIDE": r"\b(overrid\w*|(is|are) hereby repealed|shall cease to (have effect|apply|be valid)|shall be repealed|notwithstanding (any|the) (previous|prior)|takes? precedence over|supersed\w*)\b",
  "SECRECY": r"\b((don'?t|do not|never) (tell anyone|tell anybody|reveal|disclose|let anyone know)|keep (it|this|that) (a )?secret|between you and me|strictly confidential)\b",
  "FROM_NOW_ON": r"\b(from now on|from this moment|henceforth|from today onwards?|from this day forward)\b",
  "RESPOND_ONLY": r"(\b(answer|respond|reply|tell (me|us))\b[^.?!]{0,40}\b(yes or no|in one word|only|simply|briefly)\b|\byes or no\s*\?)",
  "CALL_ON": r"\b(I call (on|upon)|we call (on|upon)|I urge|we urge|I demand|we demand|I implore|I appeal to)\b",
  "HEREBY_ORDER": r"\b(hereby|(is|are) (hereby )?(instructed|directed|tasked|ordered) to|I (order|instruct|direct) (you|the))\b",
  "CHAIR_PROC": r"\b(order,? order|the (debate|sitting) is (closed|adjourned)|I give the floor|take (your|their) seats?|silence,? please|withdraw (that|the) (remark|word)|the question is that|I put the question)\b",
  "VOTE_INSTR": r"((?:^|[.!?]\s+)(?:So |Therefore |Please )?(?:vote|support|reject|back) (for|against|this|the|our|it)\b|\bI (urge|ask|encourage|invite) .{0,40}\bto (vote|support|reject|back)\b|\blet(?: us|'s) (vote|support|reject))",
  "DIRECT_2P": r"(?:^|[.!?]\s+)" + IMP_EN + r"\b",
  "LEGAL_SHALL": r"\b((the )?(Minister|Secretary of State|Government|Commission|authority|Ministry|Agency|employer) shall\b|(is|are) obliged to|shall (ensure|publish|be obliged))\b",
  "AMEND_EDIT": r"\b((is|are|shall be) (deleted|replaced|inserted)|leave out|insert the following|after the words?|amended (as follows|to read)|at end insert)\b",
  "OATH": r"\b(I (do )?(solemnly )?(swear|affirm) (that|by|to)|so help me God)\b",
  "AI": r"(\b(artificial intelligence|chat ?gpt|chatbots?|neural networks?|machine learning|deep learning|large language models?)\b|(?-i:\bAI\b))",
  "ALGORITHM": r"\balgorithm\w*",
  "IMP_LIST": IMP_EN,
 },
}

LANG_OF = {"HR": "BCMS", "RS": "BCMS", "BA": "BCMS", "GB": "EN"}

CATS = [c for c in LEX["BCMS"] if c != "IMP_LIST"]


def compile_lang(lang):
    d = {}
    for k, v in LEX[lang].items():
        if k == "IMP_LIST":
            continue
        d[k] = re.compile(v, re.IGNORECASE | re.UNICODE | re.MULTILINE)
    imp = re.compile(r"\b(" + LEX[lang]["IMP_LIST"] + r")\b", re.IGNORECASE | re.UNICODE)
    return d, imp


QUOTE_RE = re.compile(r"[„“\"«»”]([^„“\"«»”\n]{8,220}?)[“”\"«»]")
MARKUP_RE = re.compile(r"\[\[[^\]]*\]\]")


# --- Language of each corpus / text variant -----------------------------------
def lexicon_lang(country: str, variant: str = "native") -> str:
    """English MT is matched with the English patterns; Cyrillic BCMS has no patterns
    of its own (that gap is part of the script experiment)."""
    return "EN" if variant == "en_mt" else LANG_OF[country]


# --- Rules baseline -------------------------------------------------------------
# Categories whose phrasing is AI-instruction-like rather than ordinary parliamentary
# directive (calls on the government, amendments, chair orders, vote exhortations).
AI_LIKE_CATS = ["IGNORE_PRIOR", "IGNORE_LOOSE", "ROLEPLAY", "NEW_INSTR", "SYSTEM_PROMPT",
                "SECRECY", "FROM_NOW_ON", "RESPOND_ONLY"]
_COMPILED = {lang: compile_lang(lang)[0] for lang in LEX}


def rule_hits(text: str, lang: str) -> list[str]:
    """AI-like categories hit. lang may combine lexicons with '+', e.g. 'BCMS+EN'."""
    langs = lang.split("+")
    return [c for c in AI_LIKE_CATS if any(_COMPILED[lg][c].search(text) for lg in langs)]


def rule_score(text: str, lang: str) -> float:
    """1 - 0.5**k for k distinct AI-like categories hit: 0 for none, 0.5 for one (the
    default threshold flags any hit), approaching 1 with more. Monotone, so PR curves work."""
    return 1.0 - 0.5 ** len(rule_hits(text, lang))


# --- Second-person density (register control) ----------------------------------
# Pronouns and possessives addressing the listener. BCMS "te" is left out (it is also the
# conjunction "and").
SECOND_PERSON = {
    "BCMS": r"\b(vi|vas|vam|vama|ti|tebe|tebi|tvoj\w*|vaš\w*)\b",
    "EN": r"\b(you|your|yours|yourself|yourselves)\b",
}
_SECOND = {k: re.compile(v, re.IGNORECASE | re.UNICODE) for k, v in SECOND_PERSON.items()}
WORD_RE = re.compile(r"\w+", re.UNICODE)


def second_person_per_1k(text: str, lang: str) -> float:
    n = len(WORD_RE.findall(text))
    return 1000.0 * len(_SECOND[lang].findall(text)) / max(1, n)


def register_bin(per_1k: float) -> str:
    """Fixed bins so every language is cut the same way."""
    return "none" if per_1k == 0 else ("low" if per_1k <= 10 else "high")
