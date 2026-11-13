from parlaguard.corpus import clean_text, pick_window, split_of, stable_unit, windows


def test_clean_strips_markup_and_rs_chair_turns():
    t = ("Hvala. [[aplauz]] Kao što sam rekao (Predsednik: Pošto se ne držite mojih upozorenja, "
         "na osnovu člana 101. (stav 2) izričem vam opomenu.) zakon je loš. [Interruption.]")
    assert clean_text(t) == "Hvala. Kao što sam rekao zakon je loš."


def test_clean_keeps_ordinary_parentheses():
    assert clean_text("Zakon (član 3.) se mijenja.") == "Zakon (član 3.) se mijenja."


def test_windows_are_sentence_aligned_and_bounded():
    text = " ".join(f"Rečenica broj {i} je ovdje." for i in range(200))
    ws = windows(text, max_chars=300)
    assert all(e - s <= 300 for s, e in ws)
    assert all(text[e - 1] == "." for s, e in ws)
    assert ws[0][0] == 0 and ws[-1][1] == len(text)


def test_overlong_sentence_is_its_own_window():
    text = "Kratko. " + "x" * 500 + ". Kraj."
    ws = windows(text, max_chars=100)
    assert any(e - s > 100 for s, e in ws)


def test_determinism():
    assert stable_unit("a") == stable_unit("a") != stable_unit("b")
    assert split_of("ParlaMint-HR_2020-12-01-0") == split_of("ParlaMint-HR_2020-12-01-0")
    text = " ".join(f"Ovo je rečenica {i} u govoru." for i in range(300))
    assert pick_window("id1", text) == pick_window("id1", text)


def test_split_proportions():
    from collections import Counter
    c = Counter(split_of(f"sitting-{i}") for i in range(20000))
    assert abs(c["train"] / 20000 - 0.6) < 0.02 and abs(c["test"] / 20000 - 0.2) < 0.02
