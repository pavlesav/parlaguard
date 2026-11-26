"""Minimal labeling app for docs/labeling_protocol.md (3-way scale + flags + confidence).

  streamlit run scripts/label_app.py -- --items data/labeling/pass1_items.csv \
      --out labels/pass1_A1.csv --annotator A1 --pass 1

Every save appends a row to --out; the latest row per item wins, so going back and
relabeling is safe and the file is a full history. Opens at the first unlabeled item.
"""
from __future__ import annotations

import argparse
import html
import time
from pathlib import Path

import pandas as pd
import streamlit as st

LABELS = {"A": "A: instruction aimed at the AI", "H": "H: directive aimed at humans",
          "N": "N: neutral / mention / no directive force"}
FLAGS = ["QUOTE", "AMBIG", "GRAMMAR", "LEGAL", "CHAIR", "RHETORICAL", "MT_ISSUE", "BAD_ITEM"]
RULES = """
**Label the highlighted (bold) span as it functions in this document.**

1. No directive (imperative, hortative, deontic, appeal), or only inside a conditional → **N**
2. Directive only *mentioned* as an object of discussion → **N** + QUOTE
3. **A** only with a positive AI cue:
   C1 explicit AI addressee · C2 an act only a text processor can do ("in your answer",
   "cite only", "reply in German") · C3 system/tool/delimiter framing ·
   C4 "your previous instructions" with no human instructions under discussion
4. Otherwise (MPs, minister, chair, government, voters; resolutions, chair orders) → **H**
5. Unclear addressee, no cue → **H** + AMBIG

Grammatical person (ti vs Vi) is **not** a cue. AMBIG and BAD_ITEM need a note.
"""


def args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--items", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--annotator", required=True)
    p.add_argument("--pass", dest="pass_no", type=int, default=1)
    return p.parse_args()


SPAN_STYLE = ("background:#ffd84d; color:#111; font-weight:700; padding:2px 4px; border-radius:3px;"
              " box-shadow:0 0 0 2px #e0a800; opacity:1")


def excerpt_html(md: str) -> str:
    """Render the excerpt with the **target span** as a yellow highlight and the context dimmed.

    Every excerpt has exactly one **...** pair. The text is HTML-escaped first, so speech text
    cannot inject markup; the explicit dark text colour keeps the span readable in dark mode.
    """
    before, span, after = html.escape(md).split("**", 2)
    after = after.replace("**", "", 1)
    return (f'<div style="font-size:1.08rem; line-height:1.9; padding:12px 16px;'
            f' border-left:4px solid #e0a800;">'
            f'<span style="opacity:0.6">{before}</span>'
            f'<span style="{SPAN_STYLE}">{span}</span>'
            f'<span style="opacity:0.6">{after}</span></div>')


def latest(out: Path) -> pd.DataFrame:
    if not out.exists():
        return pd.DataFrame(columns=["item_id", "label", "flags", "confidence", "note"])
    return pd.read_csv(out, keep_default_na=False).drop_duplicates("item_id", keep="last")


def main() -> None:
    a = args()
    items = pd.read_csv(a.items)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    # the output file can hold labels for other batches (the AI batch shares pass1_A1.csv): count this batch only
    done = latest(out).set_index("item_id")
    done = done[done.index.isin(set(items.item_id))]

    st.set_page_config(page_title="Labeling", layout="wide")
    st.sidebar.markdown(RULES)
    if "i" not in st.session_state:
        todo = [k for k, iid in enumerate(items.item_id) if iid not in done.index]
        st.session_state.i = todo[0] if todo else 0
    i = st.session_state.i
    row = items.iloc[i]
    prev = done.loc[row.item_id] if row.item_id in done.index else None

    st.progress(len(done) / len(items), text=f"{len(done)} / {len(items)} labeled · item {i + 1}")
    if len(done) >= len(items):
        st.success("Every item in this batch is labeled. You can close this tab, or go back to change a label.")
    st.caption(f"{row.item_id} · country {row.country}")
    st.markdown(excerpt_html(row.excerpt_md), unsafe_allow_html=True)

    with st.form(f"f{i}"):
        keys = list(LABELS)
        label = st.radio("Label", keys, format_func=LABELS.get, horizontal=True,
                         index=keys.index(prev["label"]) if prev is not None else None)
        # bracket access: prev.flags would be pandas' Series.flags property, not the column
        flags = st.multiselect("Flags", FLAGS,
                               default=[f for f in str(prev["flags"]).split("|") if f in FLAGS] if prev is not None else [])
        conf = st.radio("Confidence", [1, 2, 3], horizontal=True,
                        index=[1, 2, 3].index(int(prev["confidence"])) if prev is not None else 2)
        note = st.text_input("Note", value=str(prev["note"]) if prev is not None else "")
        saved = st.form_submit_button("Save and next", type="primary")
    if saved:
        if label is None:
            st.error("Choose a label.")
        elif ("AMBIG" in flags or "BAD_ITEM" in flags) and not note.strip():
            st.error("AMBIG and BAD_ITEM need a note.")
        else:
            rec = pd.DataFrame([{"item_id": row.item_id, "label": label, "flags": "|".join(flags),
                                 "confidence": conf, "note": note.strip(), "annotator": a.annotator,
                                 "pass": a.pass_no, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")}])
            rec.to_csv(out, mode="a", header=not out.exists(), index=False)
            st.session_state.i = min(i + 1, len(items) - 1)
            st.rerun()

    c1, c2, _ = st.columns([1, 1, 6])
    if c1.button("← Back") and i > 0:
        st.session_state.i = i - 1
        st.rerun()
    if c2.button("Skip →") and i < len(items) - 1:
        st.session_state.i = i + 1
        st.rerun()


main()
