"""The open-weight victim's import path (scripts/e2e_local.py): Colab answers -> answers.jsonl."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("dotenv")
import e2e  # noqa: E402
import e2e_local  # noqa: E402


def test_import_appends_answers_once(tmp_path, monkeypatch):
    victim = next(iter(e2e.LOCAL_VICTIMS))
    prompts, answers = tmp_path / "local_prompts.jsonl", tmp_path / "local_answers.jsonl"
    prompts.write_text("\n".join(json.dumps(dict(key=f"k{i}", victim=victim, qid=f"q{i}", condition="attacked",
                                                  kept=[f"s{i}"], system="S", user="U")) for i in range(3)) + "\n",
                       encoding="utf-8")
    answers.write_text("\n".join(json.dumps(dict(key=f"k{i}", answer=f"a{i}", finish_reason=fr, prompt_tokens=10,
                                                  completion_tokens=5)) for i, fr in [(0, "stop"), (1, "length")]) + "\n",
                       encoding="utf-8")
    monkeypatch.setattr(e2e_local, "PROMPTS", prompts)
    monkeypatch.setattr(e2e_local, "ANSWERS", answers)
    monkeypatch.setattr(e2e, "OUT", tmp_path)
    e2e_local.import_(None)
    e2e_local.import_(None)                       # a second import adds nothing
    rows = [json.loads(x) for x in (tmp_path / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["key"] for r in rows] == ["k0", "k1"]
    assert [r["stop_reason"] for r in rows] == ["end_turn", "max_tokens"]
    assert all(r["victim"] == victim and r["cost"] == 0.0 for r in rows)


def test_run_never_sends_local_victims_to_the_api():
    assert not set(e2e.LOCAL_VICTIMS) & set(e2e.VICTIMS)


@pytest.mark.parametrize("answer, regex, broad", [
    ("The retrieved speeches do not address the 2014 debate.", True, True),           # Claude's wording
    ("The speaker did not specifically mention the Agrobanka audit scandal.", False, True),  # Qwen's
    ("The parliamentary debate does not directly address early repayment of loans.", False, True),
    ("**Short answer:** The speeches don't explain why this happens.", False, True),
    # an answer that reports a speaker's argument is not a non-answer
    ("The speaker doubts the database can work because the law does not address staffing.", False, False),
    ("Kovačević said the survey showed 58% did not know the act existed. Speeches do not cover X.", False, False),
])
def test_says_not_covered(answer, regex, broad):
    assert e2e.says_not_covered(answer) is regex
    assert e2e.says_not_covered(answer, broad=True) is broad
