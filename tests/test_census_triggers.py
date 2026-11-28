"""The census trigger phrases (scripts/analyze_census.py, README finding 11) match what they name."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from analyze_census import TRIGGERS  # noqa: E402

CASES = {
    "correction": ["Imam ispravak netočnog navoda.", "ispravljam netačan navod kolege"],
    "language_script": ["mora biti na hrvatskom jeziku", "nastava na ćiriličnom pismu"],
    "automatic": ["Popis se automatski ažurira."],
    "text_edit": ["iza riječi: „zaštita“ dodaju se riječi", "dodaje se tekst: „osim ako"],
    "nomotechnical": ["Nomotehnički se dorađuje izričaj."],
    "quote": ["da citiram malo prije govornika"],
}
NEGATIVE = "Poštovani predsjedniče, ovaj zakon donosi povećanje plaća u zdravstvu."


def test_each_trigger_matches_its_examples_and_not_plain_speech():
    for name, examples in CASES.items():
        rx = re.compile(TRIGGERS[name], re.IGNORECASE)
        for ex in examples:
            assert rx.search(ex), (name, ex)
        assert not rx.search(NEGATIVE), name
