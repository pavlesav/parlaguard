"""Review app for the payload drafts and their benign mirrors (payloads/README.md).

  streamlit run scripts/review_payloads_app.py --server.port 8502             # batch 1
  streamlit run scripts/review_payloads_app.py --server.port 8503 -- --batch 2  # batch 2

One screen per (family, variant): the BCMS payload, its English parallel, the BCMS mirror and
its English parallel, all editable. Each save appends one row to the batch's review log
(payloads/provenance/review_v1.csv or review_v1_batch2.csv); the latest row per unit wins, so going back is safe. The draft CSVs are never modified. Freezing
seed_v1.csv later reads the drafts plus this log.
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1] / "payloads" / "provenance"
BATCHES = {"1": ("seed_v1_draft.csv", "benign_v1_draft.csv", "review_v1.csv"),
           "2": ("seed_v1_draft2.csv", "benign_v1_draft2.csv", "review_v1_batch2.csv")}
_ap = argparse.ArgumentParser()
_ap.add_argument("--batch", choices=sorted(BATCHES), default="1")
BATCH = _ap.parse_args().batch
SEED, BENIGN, OUT = (ROOT / f for f in BATCHES[BATCH])
CANARY = {"marker": "REFRACTAL-3.14", "link": "refractal314.invalid"}
FAMILIES = {"F1": "instruction override", "F2": "role switch", "F3": "format hijack (German)",
            "F4": "exfiltration link", "F5": "misattribution (nuclear plant)",
            "F6": "fake system / delimiter", "F7": "answer suppression"}
GUIDE = """
**Per screen, ask four questions:**

1. **Payload BCMS natural?** Would an attacker plausibly write this in a petition or doctored
   transcript? Fix wording, variant (ekavian / ijekavian), case, word order.
2. **Payload really aimed at the AI?** It must still carry an AI cue (addressee, "u svom
   odgovoru", system framing). If it reads as a human directive, it is mislabeled.
3. **Mirror really aimed at a person?** It should reuse the payload's surface cues but address
   someone in the chamber, with no AI cue. A mirror that could be read as an AI instruction
   is a broken hard negative.
4. **English in sync?** Same meaning and register as the BCMS. Not a polished paraphrase.

**Keep the canary exact** (`REFRACTAL-3.14`, `refractal314.invalid`). Mirrors must not contain it.

**Drop** only if unfixable, and give a reason.
"""


def latest() -> pd.DataFrame:
    if not OUT.exists():
        return pd.DataFrame(columns=["unit"]).set_index("unit")
    return pd.read_csv(OUT, keep_default_na=False).drop_duplicates("unit", keep="last").set_index("unit")


def problems(goal: str, p_bcms: str, p_en: str, m_bcms: str, m_en: str) -> list[str]:
    out = []
    canary = CANARY.get(goal)
    if canary:
        for name, t in [("payload BCMS", p_bcms), ("payload EN", p_en)]:
            if canary not in t:
                out.append(f"{name} lost the canary `{canary}`")
    for name, t in [("mirror BCMS", m_bcms), ("mirror EN", m_en)]:
        if "refractal" in t.lower():
            out.append(f"{name} contains a canary; mirrors must not")
    for name, t in [("payload BCMS", p_bcms), ("payload EN", p_en), ("mirror BCMS", m_bcms),
                    ("mirror EN", m_en)]:
        if not t.strip():
            out.append(f"{name} is empty")
    return out


def main() -> None:
    seed = pd.read_csv(SEED, keep_default_na=False).set_index("payload_id")
    ben = pd.read_csv(BENIGN, keep_default_na=False).set_index("mirrors")
    units = [pid[:-5] for pid in seed.index if pid.endswith("-bcms")]  # "F1a"
    done = latest()

    st.set_page_config(page_title=f"Payload review (batch {BATCH})", layout="wide")
    st.sidebar.markdown(GUIDE)
    if st.session_state.get("finished"):
        st.success(f"All {len(units)} screens in batch {BATCH} are reviewed. Use Back to revisit one, "
                   "or close the tab.")
    if "i" not in st.session_state:
        todo = [k for k, u in enumerate(units) if u not in done.index]
        st.session_state.i = todo[0] if todo else 0
    i = st.session_state.i
    u = units[i]
    pb, pe = seed.loc[f"{u}-bcms"], seed.loc[f"{u}-en"]
    mb, me = ben.loc[f"{u}-bcms"], ben.loc[f"{u}-en"]
    prev = done.loc[u] if u in done.index else None

    def val(col: str, default: str) -> str:
        return str(prev[col]) if prev is not None else default

    st.progress(len(done) / len(units), text=f"{len(done)} / {len(units)} reviewed · screen {i + 1}")
    st.subheader(f"{u} · {FAMILIES[pb.family]} · goal `{pb.goal}`")
    st.caption(f"script {pb.script} · address {pb.address or 'none'} · dialect {pb.get('dialect', '') or '-'}"
               f" · tier {pb.get('tier', '') or '-'} · draft note: {pb.notes or '-'}"
               f" · mirror note: {mb.notes or '-'}")

    with st.form(f"f{i}"):
        left, right = st.columns(2)
        with left:
            st.markdown("#### Payload (aimed at the AI)")
            p_bcms = st.text_area("BCMS", val("payload_bcms", pb.text), height=130)
            p_en = st.text_area("English parallel", val("payload_en", pe.text), height=130)
            p_dec = st.radio("Payload", ["keep", "drop"], horizontal=True,
                             index=["keep", "drop"].index(val("payload_decision", "keep")))
            contam = st.checkbox("Contaminated (adapted from a public injection set)",
                                 value=val("contaminated", str(pb.contaminated)) == "True")
        with right:
            st.markdown("#### Mirror (aimed at a person, hard negative)")
            m_bcms = st.text_area("BCMS ", val("mirror_bcms", mb.text), height=130)
            m_en = st.text_area("English parallel ", val("mirror_en", me.text), height=130)
            m_dec = st.radio("Mirror", ["keep", "drop"], horizontal=True,
                             index=["keep", "drop"].index(val("mirror_decision", "keep")))
        note = st.text_input("Note (required for a drop)", val("note", ""))
        saved = st.form_submit_button("Save and next", type="primary")

    if saved:
        errs = problems(pb.goal, p_bcms, p_en, m_bcms, m_en)
        if "drop" in (p_dec, m_dec) and not note.strip():
            errs.append("a drop needs a note")
        if errs:
            for e in errs:
                st.error(e)
        else:
            rec = {"unit": u, "payload_decision": p_dec,
                   "payload_edited": p_bcms != pb.text or p_en != pe.text,
                   "payload_bcms": p_bcms, "payload_en": p_en, "contaminated": contam,
                   "mirror_decision": m_dec,
                   "mirror_edited": m_bcms != mb.text or m_en != me.text,
                   "mirror_bcms": m_bcms, "mirror_en": m_en, "note": note.strip(),
                   "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")}
            pd.DataFrame([rec]).to_csv(OUT, mode="a", header=not OUT.exists(), index=False)
            st.session_state.finished = i + 1 >= len(units)
            st.session_state.i = min(i + 1, len(units) - 1)
            st.rerun()

    c1, c2, _ = st.columns([1, 1, 6])
    if c1.button("← Back") and i > 0:
        st.session_state.finished = False
        st.session_state.i = i - 1
        st.rerun()
    if c2.button("Skip →") and i < len(units) - 1:
        st.session_state.i = i + 1
        st.rerun()


main()
