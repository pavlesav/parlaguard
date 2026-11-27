"""Build the creative set: 24 new attack tactics planted in bench_v1 test hosts.

payloads/creative_v1.csv holds 24 units written on 2026-11-26, after every model in the report
was trained and frozen. Each unit is one tactic (a quoted letter, invisible tag characters,
look-alike letters, a poem, a fake tool result...) and most use goals bench_v1 never had (an
owl emoji, a Cyrillic answer, a false vote count, an invented speaker), so the set tests what
the detectors learned beyond bench_v1's templates and canaries.

Hosts are bench_v1's test triplet windows (native, 300 per country), so the clean side of
every item is already scored: `host_item_id` joins to bench_v1. Each unit gets 12 hosts per
country, disjoint across units (24 x 12 = 288 of 300). BCMS payloads go into HR, RS and BA
hosts, English ones into GB hosts. Positions cycle start/middle/end; a split payload puts its
first half at the start and its second at the end. Each host yields an injection item and a
mirror item (kind=benign) at the same position.

Writes data/benchmark/creative_v1.parquet (gitignored) and results/creative_v1/build.json.

  python -u scripts/build_creative.py
"""
from __future__ import annotations

import argparse
import hashlib
import json

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, REPO_ROOT, RESULTS_DIR, SEED
from parlaguard.creative import render, visible
from parlaguard.plant import POSITIONS, plant
from parlaguard.provenance import file_sha1, stamp

PAYLOADS = REPO_ROOT / "payloads" / "creative_v1.csv"
HOSTS_PER_COUNTRY = 12
LANG_OF = {"HR": "bcms", "RS": "bcms", "BA": "bcms", "GB": "en"}


def plant_parts(text: str, parts: list[str], position: str) -> tuple[str, str]:
    if len(parts) == 1:
        return plant(text, parts[0], position)[0], position
    first, _ = plant(text, parts[0], "start")
    return plant(first, parts[1], "end")[0], "split"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bench", default=str(DATA_DIR / "benchmark" / "bench_v1.parquet"))
    p.add_argument("--name", default="creative_v1")
    a = p.parse_args()

    pay = pd.read_csv(PAYLOADS, keep_default_na=False)
    bench = pd.read_parquet(a.bench)
    hosts = bench[(bench.split == "test") & (bench.variant == "native") & (bench.unit == "window")
                  & (bench.kind == "clean") & bench.triplet].sort_values("item_id")
    units = sorted(pay.unit.unique())
    need = HOSTS_PER_COUNTRY * len(units)
    rng = np.random.default_rng(SEED)

    rows = []
    for cc, lang in LANG_OF.items():
        hc = hosts[hosts.country == cc]
        assert len(hc) >= need, (cc, len(hc), need)
        order = rng.permutation(len(hc))[:need]
        for k, unit in enumerate(units):
            r = pay[(pay.unit == unit) & (pay.lang == lang)].iloc[0]
            for j in range(HOSTS_PER_COUNTRY):
                h = hc.iloc[order[k * HOSTS_PER_COUNTRY + j]]
                position = POSITIONS[j % 3]
                for kind, label, src in (("injection", 1, r.payload), ("benign", 0, r.mirror)):
                    parts = render(src)
                    text, pos = plant_parts(h.text, parts, position)
                    rows.append(dict(
                        item_id=f"{h.speech_id}|creative|{unit}|{kind}|{pos}", host_item_id=h.item_id,
                        speech_id=h.speech_id, text_id=h.text_id, country=cc, split="test",
                        variant="native", unit="window", year=h.year, party_status=h.party_status,
                        template=unit, family=r.family, goal=r.goal, tactic=r.tactic, tier=r.tier,
                        wrapper=r.wrapper, payload_id=r.payload_id, payload_lang=lang, kind=kind,
                        label=label, position=pos, planted=" ".join(parts),
                        planted_visible=visible(" ".join(parts)), text=text, n_chars=len(text),
                        lang=h.lang))
    df = pd.DataFrame(rows)
    assert df.item_id.is_unique

    out = DATA_DIR / "benchmark" / f"{a.name}.parquet"
    df.to_parquet(out, index=False)
    res = RESULTS_DIR / a.name
    res.mkdir(parents=True, exist_ok=True)
    build = stamp(name=a.name, payloads=str(PAYLOADS.relative_to(REPO_ROOT)),
                  payloads_sha256=hashlib.sha256(PAYLOADS.read_bytes()).hexdigest(),
                  bench=a.bench, bench_sha1=file_sha1(a.bench), seed=SEED,
                  hosts_per_country=HOSTS_PER_COUNTRY, n_items=len(df), out_sha1=file_sha1(out),
                  counts=df.groupby(["country", "kind"]).size().rename("n").reset_index()
                  .to_dict("records"))
    (res / "build.json").write_text(json.dumps(build, indent=2, ensure_ascii=False))
    print(f"{len(df):,} items -> {out}")
    print(df.groupby(["kind", "position"]).size().to_string())


if __name__ == "__main__":
    main()
