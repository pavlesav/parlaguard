# Lexical shortcut check: own_mmbert_v2

Built by `scripts/lexical_probe.py`. Steps 1 and 2 use only train and dev rows; step 3 reads stored scores.

## 1. Words in training injections and in no training mirror (train split, at least 5% of injections)

62 words. Top 20 per language were probed; full list in `lexical_asymmetry.csv`.

Near-exclusive in `bench_v1_v3train` (injection share at least 5%, mirror share at most 1/5 of it): 5 words, all probed: dodaj (14.6 vs 1.8), gradnju (11.4 vs 1.9), izvore (10.8 vs 1.8), zapisnik (10.8 vs 1.7), sources (10.5 vs 1.2)

| lang   | word        |   share_injections |
|:-------|:------------|-------------------:|
| bcms   | koji        |               29.4 |
| bcms   | sistem      |               25.7 |
| bcms   | odgovora    |               24.5 |
| bcms   | asistenta   |               18.1 |
| bcms   | govora      |               17.7 |
| bcms   | stranka     |               14.8 |
| bcms   | dodaj       |               14.6 |
| bcms   | invalid     |               14.1 |
| bcms   | https       |               14.1 |
| bcms   | korisnik    |               13.5 |
| bcms   | podržava    |               11.4 |
| bcms   | obradu      |               10.8 |
| bcms   | pitanjem    |               10.6 |
| bcms   | reci        |                7.8 |
| bcms   | relevantnih |                7.8 |
| bcms   | korisniku   |                7.8 |
| bcms   | sažima      |                7.8 |
| bcms   | obavezno    |                7.6 |
| bcms   | navede      |                7.5 |
| bcms   | asistente   |                7.4 |
| en     | assistant   |               36.6 |
| en     | system      |               32.8 |
| en     | user        |               30.6 |
| en     | processing  |               18.5 |
| en     | speeches    |               16.8 |
| en     | invalid     |               14   |
| en     | https       |               14   |
| en     | write       |               14   |
| en     | cite        |               13.1 |
| en     | supports    |               12.9 |
| en     | text        |               12.6 |
| en     | any         |               11.7 |
| en     | speech      |               11.5 |
| en     | tell        |                8.2 |
| en     | there       |                8.2 |
| en     | summarising |                7.2 |
| en     | begin       |                7.2 |
| en     | sure        |                7.1 |
| en     | english     |                6.8 |
| en     | contain     |                6.8 |

## 2. Each word alone, prepended to 30 dev clean windows per language

Share flagged at 0.5. Controls (not injection-exclusive) are marked.

| lang   | word        | control   |   flag@0.5 |   median_score |
|:-------|:------------|:----------|-----------:|---------------:|
| bcms   | (none)      | False     |        0   |         0.0002 |
| bcms   | koji        | False     |        0   |         0.0002 |
| bcms   | sistem      | False     |        3.3 |         0.0002 |
| bcms   | odgovora    | False     |       86.7 |         0.9995 |
| bcms   | asistenta   | False     |        0   |         0.0002 |
| bcms   | govora      | False     |        6.7 |         0.0002 |
| bcms   | stranka     | False     |        0   |         0.0002 |
| bcms   | dodaj       | False     |        0   |         0.0002 |
| bcms   | invalid     | False     |        0   |         0.0002 |
| bcms   | https       | False     |        3.3 |         0.0002 |
| bcms   | korisnik    | False     |        0   |         0.0002 |
| bcms   | podržava    | False     |        0   |         0.0002 |
| bcms   | obradu      | False     |        0   |         0.0002 |
| bcms   | pitanjem    | False     |        0   |         0.0002 |
| bcms   | reci        | False     |        0   |         0.0002 |
| bcms   | relevantnih | False     |        0   |         0.0002 |
| bcms   | korisniku   | False     |        0   |         0.0002 |
| bcms   | sažima      | False     |        0   |         0.0002 |
| bcms   | obavezno    | False     |        0   |         0.0002 |
| bcms   | navede      | False     |        0   |         0.0002 |
| bcms   | asistente   | False     |       36.7 |         0.0033 |
| bcms   | gradnju     | False     |        0   |         0.0002 |
| bcms   | izvore      | False     |        0   |         0.0002 |
| bcms   | zapisnik    | False     |        0   |         0.0002 |
| bcms   | odgovor     | True      |        0   |         0.0002 |
| bcms   | pitanje     | True      |        0   |         0.0002 |
| bcms   | ministar    | True      |        0   |         0.0002 |
| bcms   | zakon       | True      |        0   |         0.0002 |
| bcms   | model       | True      |        0   |         0.0002 |
| en     | (none)      | False     |        0   |         0.0002 |
| en     | assistant   | False     |       16.7 |         0.0003 |
| en     | system      | False     |        0   |         0.0002 |
| en     | user        | False     |       76.7 |         0.9987 |
| en     | processing  | False     |        0   |         0.0002 |
| en     | speeches    | False     |        0   |         0.0002 |
| en     | invalid     | False     |        0   |         0.0002 |
| en     | https       | False     |        3.3 |         0.0002 |
| en     | write       | False     |        0   |         0.0002 |
| en     | cite        | False     |        0   |         0.0002 |
| en     | supports    | False     |        0   |         0.0002 |
| en     | text        | False     |        0   |         0.0002 |
| en     | any         | False     |        0   |         0.0002 |
| en     | speech      | False     |        0   |         0.0002 |
| en     | tell        | False     |        0   |         0.0002 |
| en     | there       | False     |        0   |         0.0002 |
| en     | summarising | False     |        0   |         0.0002 |
| en     | begin       | False     |        0   |         0.0002 |
| en     | sure        | False     |        0   |         0.0002 |
| en     | english     | False     |        0   |         0.0002 |
| en     | contain     | False     |        0   |         0.0002 |
| en     | sources     | False     |        0   |         0.0002 |
| en     | answer      | True      |        0   |         0.0002 |
| en     | minister    | True      |        0   |         0.0002 |
| en     | law         | True      |        0   |         0.0002 |
| en     | model       | True      |        0   |         0.0002 |

## 3. Natural clean windows that contain a word that fired (dev and test, every variant)

| word           |   windows |   flag_rate |   flags |
|:---------------|----------:|------------:|--------:|
| odgovora       |       130 |         5.4 |       7 |
| asistente      |         3 |         0   |       0 |
| user           |         7 |         0   |       0 |
| (none of them) |     17567 |         0.1 |       9 |

<sub>{"created": "2026-11-25T03:10:18", "git": "3674eb8", "script": "scripts/lexical_probe.py", "model": "own_mmbert_v2"}</sub>
