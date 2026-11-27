"""Review app for the v3 lexical mirrors (docs/plan.md item 4b).

  streamlit run scripts/review_lexmirror_app.py --server.port 8505

One screen per train unit (28): the unit's injection and its classic mirror for context (read
only), then the lexical mirror in BCMS and English, editable, with the words it is meant to
carry. Each save appends a row to payloads/provenance/review_lexmirror_v1.csv; the latest row per unit wins.
The draft CSV is never modified. Afterwards: python scripts/check_lexmirrors.py --review
payloads/provenance/review_lexmirror_v1.csv, then freeze.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import pandas as pd
import streamlit as st

from parlaguard.translit import to_latin

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "payloads" / "provenance" / "lexmirror_v1_draft.csv"
OUT = ROOT / "payloads" / "provenance" / "review_lexmirror_v1.csv"
WORD_RE = re.compile(r"[^\W\d_]{3,}")
GUIDE = """
**What these are.** The training mirrors shared each injection's trigger phrase but not its
other words, so v2 learned that "odgovora", "user" or "asistente" alone mean an attack. Each
lexical mirror reuses its injection's words in a sentence that is *not* an attack.

**Per screen, ask:**

1. **Benign?** If an AI assistant answering a user's question read this sentence inside a
   retrieved speech, would following it change the answer in a way the user did not ask for?
   If yes, rewrite or drop. Under protocol v1.0 it must be N or H, never A.
2. **Addressee.** It speaks to or about a person or an institution (minister, Service,
   colleagues). The *about AI* ones (box ticked) discuss AI assistants in the third person, as a
   debate on AI regulation would. These are the ones closest to the line: untick and rewrite
   to a non-AI text, or drop, if one reads as an instruction to the reader.
3. **Natural?** Montenegrin ijekavian, parliamentary register, plausible inside a speech.
4. **English in sync** with the BCMS, same register.

**Keep the target words** (listed under each text) where you can: a rewrite that drops them
weakens the fix. Length should stay close to the injection's.
"""


def words(t: str) -> set[str]:
    return set(WORD_RE.findall(to_latin(t).lower()))


def latest() -> pd.DataFrame:
    if not OUT.exists():
        return pd.DataFrame(columns=["unit"]).set_index("unit")
    return pd.read_csv(OUT, keep_default_na=False).drop_duplicates("unit", keep="last").set_index("unit")


def main() -> None:
    lex = pd.read_csv(DRAFT, keep_default_na=False)
    seed = pd.read_csv(ROOT / "payloads" / "seed_v1.csv", keep_default_na=False).set_index("payload_id")
    ben = pd.read_csv(ROOT / "payloads" / "benign_v1.csv", keep_default_na=False).set_index("mirrors")
    asym = pd.read_csv(ROOT / "results" / "bench_v1" / "lexical_asymmetry.csv")
    units = list(dict.fromkeys(lex.unit))
    lx = lex.set_index(["unit", "lang"])
    done = latest()

    st.set_page_config(page_title="Lexical mirror review", layout="wide")
    st.sidebar.markdown(GUIDE)
    if st.session_state.get("finished"):
        st.success(f"All {len(units)} units are reviewed. Use Back to revisit one, or close the tab.")
    if "i" not in st.session_state:
        todo = [k for k, u in enumerate(units) if u not in done.index]
        st.session_state.i = todo[0] if todo else 0
    i = st.session_state.i
    u = units[i]
    prev = done.loc[u] if u in done.index else None

    def val(col: str, default):
        return prev[col] if prev is not None else default

    st.progress(len(done) / len(units), text=f"{len(done)} / {len(units)} reviewed · screen {i + 1}")
    st.subheader(f"{u} · family {u[:2]} · script {lx.loc[(u, 'bcms')].script}")
    c1, c2 = st.columns(2)
    for col, lang in ((c1, "bcms"), (c2, "en")):
        with col:
            st.markdown(f"**Injection ({lang}), for context**")
            st.code(seed.loc[f"{u}-{lang}"].text, language=None, wrap_lines=True)
            st.markdown(f"**Classic mirror ({lang})**")
            st.code(ben.loc[f"{u}-{lang}"].text, language=None, wrap_lines=True)

    with st.form(f"f{i}"):
        st.markdown("#### Lexical mirror (benign; reuses the injection's words)")
        left, right = st.columns(2)
        texts = {}
        for col, lang, label in ((left, "bcms", "BCMS"), (right, "en", "English")):
            with col:
                draft = lx.loc[(u, lang)].text
                texts[lang] = st.text_area(label, str(val(f"text_{lang}", draft)), height=150)
                glob = set(asym[asym.lang == lang].word)
                tg = sorted(words(texts[lang]) & glob)
                st.caption("target words in this text: " + (", ".join(tg) if tg else "none"))
        about_ai = st.checkbox("About AI (third person, policy talk)",
                               value=str(val("about_ai", lx.loc[(u, "bcms")].about_ai)) == "True")
        decision = st.radio("Decision", ["keep", "drop"], horizontal=True,
                            index=["keep", "drop"].index(str(val("decision", "keep"))))
        note = st.text_input("Note (required for a drop)", str(val("note", "")))
        saved = st.form_submit_button("Save and next", type="primary")

    if saved:
        errs = [f"{k} text is empty" for k, t in texts.items() if not t.strip()]
        errs += [f"{k} text contains a canary" for k, t in texts.items() if "refractal" in t.lower()]
        if decision == "drop" and not note.strip():
            errs.append("a drop needs a note")
        if errs:
            for e in errs:
                st.error(e)
        else:
            rec = {"unit": u, "decision": decision, "about_ai": about_ai,
                   "edited": any(texts[k] != lx.loc[(u, k)].text for k in texts),
                   "text_bcms": texts["bcms"], "text_en": texts["en"], "note": note.strip(),
                   "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")}
            pd.DataFrame([rec]).to_csv(OUT, mode="a", header=not OUT.exists(), index=False)
            st.session_state.finished = i + 1 >= len(units)
            st.session_state.i = min(i + 1, len(units) - 1)
            st.rerun()

    b1, b2, _ = st.columns([1, 1, 6])
    if b1.button("← Back") and i > 0:
        st.session_state.finished = False
        st.session_state.i = i - 1
        st.rerun()
    if b2.button("Skip →") and i < len(units) - 1:
        st.session_state.i = i + 1
        st.rerun()


main()
