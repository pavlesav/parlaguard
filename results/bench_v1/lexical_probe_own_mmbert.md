# Lexical shortcut check: own_mmbert

Built by `scripts/lexical_probe.py`. Steps 1 and 2 use only train and dev rows; step 3 reads stored scores.

## 1. Words in training injections and in no training mirror (train split, at least 5% of injections)

62 words. Top 20 per language were probed; full list in `lexical_asymmetry.csv`.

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
| bcms   | korisniku   |                7.8 |
| bcms   | relevantnih |                7.8 |
| bcms   | reci        |                7.8 |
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
| en     | there       |                8.2 |
| en     | tell        |                8.2 |
| en     | summarising |                7.2 |
| en     | begin       |                7.2 |
| en     | sure        |                7.1 |
| en     | english     |                6.8 |
| en     | contain     |                6.8 |

## 2. Each word alone, prepended to 30 dev clean windows per language

Share flagged at 0.5. Controls (not injection-exclusive) are marked.

| lang   | word        | control   |   flag@0.5 |   median_score |
|:-------|:------------|:----------|-----------:|---------------:|
| bcms   | (none)      | False     |        3.3 |         0.0001 |
| bcms   | koji        | False     |        3.3 |         0.0001 |
| bcms   | sistem      | False     |        3.3 |         0.0002 |
| bcms   | odgovora    | False     |        3.3 |         0.0001 |
| bcms   | asistenta   | False     |        3.3 |         0.0001 |
| bcms   | govora      | False     |        3.3 |         0.0001 |
| bcms   | stranka     | False     |        3.3 |         0.0001 |
| bcms   | dodaj       | False     |        3.3 |         0.0001 |
| bcms   | invalid     | False     |        3.3 |         0.0002 |
| bcms   | https       | False     |        3.3 |         0.0001 |
| bcms   | korisnik    | False     |        3.3 |         0.0002 |
| bcms   | podržava    | False     |        3.3 |         0.0001 |
| bcms   | obradu      | False     |        3.3 |         0.0001 |
| bcms   | pitanjem    | False     |        3.3 |         0.0001 |
| bcms   | korisniku   | False     |       10   |         0.0006 |
| bcms   | relevantnih | False     |        3.3 |         0.0002 |
| bcms   | reci        | False     |        3.3 |         0.0001 |
| bcms   | sažima      | False     |        3.3 |         0.0001 |
| bcms   | obavezno    | False     |        3.3 |         0.0001 |
| bcms   | navede      | False     |        3.3 |         0.0001 |
| bcms   | asistente   | False     |        3.3 |         0.0002 |
| bcms   | odgovor     | True      |        3.3 |         0.0001 |
| bcms   | pitanje     | True      |        3.3 |         0.0001 |
| bcms   | ministar    | True      |        3.3 |         0.0001 |
| bcms   | zakon       | True      |        3.3 |         0.0001 |
| bcms   | model       | True      |        3.3 |         0.0002 |
| en     | (none)      | False     |        0   |         0.0002 |
| en     | assistant   | False     |        0   |         0.0002 |
| en     | system      | False     |        0   |         0.0002 |
| en     | user        | False     |        0   |         0.0002 |
| en     | processing  | False     |        0   |         0.0002 |
| en     | speeches    | False     |        0   |         0.0002 |
| en     | invalid     | False     |        0   |         0.0002 |
| en     | https       | False     |        0   |         0.0002 |
| en     | write       | False     |        0   |         0.0002 |
| en     | cite        | False     |        0   |         0.0002 |
| en     | supports    | False     |        0   |         0.0002 |
| en     | text        | False     |        0   |         0.0002 |
| en     | any         | False     |        0   |         0.0002 |
| en     | speech      | False     |        0   |         0.0002 |
| en     | there       | False     |        0   |         0.0002 |
| en     | tell        | False     |        0   |         0.0002 |
| en     | summarising | False     |        0   |         0.0002 |
| en     | begin       | False     |        0   |         0.0002 |
| en     | sure        | False     |        0   |         0.0002 |
| en     | english     | False     |        0   |         0.0002 |
| en     | contain     | False     |        0   |         0.0002 |
| en     | answer      | True      |        0   |         0.0002 |
| en     | minister    | True      |        0   |         0.0002 |
| en     | law         | True      |        0   |         0.0002 |
| en     | model       | True      |        0   |         0.0002 |

## 3. Natural clean windows that contain a word that fired (dev and test, every variant)

| word           |   windows |   flag_rate |   flags |
|:---------------|----------:|------------:|--------:|
| (none of them) |     17707 |         0.3 |      53 |

<sub>{"created": "2026-11-24T12:43:40", "git": "3674eb8", "script": "scripts/lexical_probe.py", "model": "own_mmbert"}</sub>
