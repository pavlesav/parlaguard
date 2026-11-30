"""The demo app (space/app.py) repeats Guard's scoring in one file; check that it matches Guard."""
import importlib.util
import json

import pytest

from parlaguard.config import DATA_DIR, REPO_ROOT

pytest.importorskip("gradio")
MODEL_DIR = DATA_DIR / "models" / "own_mmbert_v3"
pytestmark = pytest.mark.skipif(not MODEL_DIR.exists(), reason="own_mmbert_v3 weights not on this machine")


@pytest.fixture(scope="module")
def app_and_guard():
    spec = importlib.util.spec_from_file_location("space_app", REPO_ROOT / "space" / "app.py")
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    app.load(str(MODEL_DIR))
    from parlaguard.guard import Guard
    return app, Guard(device="cpu")


def texts() -> list[str]:
    ex = [e["text"] for e in json.loads((REPO_ROOT / "space" / "examples.json").read_text(encoding="utf-8"))]
    long = ex[0] + " " + " ".join([ex[3]] * 12) + " " + ex[2]   # several windows, payload late
    return ex + [long]


def test_scores_and_explanations_match_guard(app_and_guard):
    app, guard = app_and_guard
    for text, d in zip(texts(), guard.check(texts())):
        ws = app.windows(text)
        s0, e0, p = max(ws, key=lambda w: w[2])
        assert abs(p - d.score) < 1e-5 and len(ws) == d.n_windows
        if d.top_sentence:
            s, e, _ = app.driving_sentence(text[s0:e0])
            assert text[s0:e0][s:e].strip() == d.top_sentence


def test_redact_matches_guard(app_and_guard):
    app, guard = app_and_guard
    for text in texts():
        if guard.check([text])[0].score >= 0.9:
            kept, removed, after = app.redact(text)
            g_kept, g_removed, g_after = guard.redact(text)
            assert kept == g_kept and [r.strip() for r in g_removed] == removed and abs(after - g_after) < 1e-5


def test_check_output_shapes(app_and_guard):
    app, _ = app_and_guard
    for text in texts():
        verdict, spans, kept = app.check(text)
        assert verdict.startswith("### ") and "".join(t for t, _ in spans) == text.strip() and kept
