# ARBOILI / arbovirus-surveillance-data — Agent Context

> Canonical context for AI coding harnesses (Cursor, Claude Code, Copilot, Codex, Aider, etc.).
> Keep this file as the single source of truth; `CLAUDE.md` points here.

## How to write here

This project is judged on how clearly it explains itself. **Everything an agent
writes in this repository follows these rules** — prose and code alike: notes,
reports, plans, README files, docstrings, comments, commit messages, and chat
answers. The author reads Portuguese and does not track the code line by line, so
every document must stand on its own without the conversation that produced it.

- **Name things for what they are, not for what they resemble.** No ladder, rung,
  floor, or common ground as the name of a concept. If a name needs a glossary,
  the name is wrong. Two different things must never share a word — "piso" meaning
  both the lowest rung and the minimum effect is the failure this rule prevents.
- **No imported jargon.** Not "landar", not "setup", not "gap" when Portuguese has
  the word. If the English term is the proper name of a thing (`rolling origin`,
  `embeddings`, `gradient boosting`), use it and gloss it in one clause the first
  time.
- **Prefer concrete verbs and numbers.** "Colocar no git", not "landar". "9.022
  casos por semana", not "~9k". A number arrives with its unit — and, when two
  windows exist, with the window it was measured on.
- **No aphorisms.** A sentence that sounds good and carries no information is
  filler. Delete it rather than polish it.
- **Write like a person, not like a model.** A document here must not read as
  though a machine produced it. These are the tics that keep coming back, and the
  ones to remove on sight:
  - **The "not X, but Y" reversal as a rhythm.** Once, to correct a confusion the
    reader actually has, it is useful. Repeated, it stages a correction nobody was
    making. Say the thing; drop the negation.
  - **The "not only… but also" and "more than a Z, it is a W" escalations.** They
    are translated filler. Keep the claim, cut the scaffolding.
  - **Emphatic adverbs that add nothing:** "de fato", "de verdade", "exatamente",
    "simplesmente", "literalmente", "de propósito", "sem exceção". Almost every one
    of them can go with the sentence unchanged.
  - **Every bullet a bolded thesis; every paragraph closing with its own summary.**
    A list is for items, not for twelve miniature arguments. If the content is a
    paragraph, write a paragraph.
  - **Meta-commentary about the document.** "Este arquivo fixa…", "é preciso dizer
    qual se está usando", "a palavra exata não aparece aqui de propósito". Say the
    content; the reader does not need the file narrating its own design.
  - **Counting the paper's own choices and calling them declared.** "Two choices
    are narrower than the standard in the field, and both are declared: the
    evaluation is retrospective, and the horizon is one week." The count, the
    label and the colon are scaffolding around two facts, and the sentence
    credits the paper for honesty instead of saying anything. Write the two
    facts. Where a choice is more conservative than the field's, say so as a
    fact about the field, not as a virtue of the text.
  - **Verdicts and praise nobody asked for.** "o mais próximo de nós", "a lacuna é
    nossa", "o mais acurado da linha". Report what the source did. Keep the
    judgement only where a claim in the paper depends on it.
  - **Corporate and machine verbs:** "alavancar", "endereçar", "impactar",
    "performar", "otimizar", "mitigar", "viabilizar", "proporcionar", "orquestrar",
    "suportar" (in the sense of allowing something). Portuguese has plain verbs —
    usar, tratar, melhorar, permitir, reduzir.
  - **Three-item lists when three is not the number.** If two things vary, say
    two. Padding to three is a habit, not a finding.
- **Report results; do not referee them.** A paper that measures which feature set
  pays its cost states the measured gain, on which weeks, at which grain, with its
  uncertainty, and then discusses what it means. It does not declare a champion, a
  classification or a knockout, and it does not pre-register a threshold below
  which a gain is called immaterial: a small gain is a measurement like any other,
  and the study's point is to try, report and discuss. What is pre-registered is
  the comparison — which sets are compared with which, on which weeks, under which
  metrics and at which settings. Calling a set "the winner" is not.
- **Answer in Brazilian Portuguese.** Code, identifiers, commit messages and
  artefact names follow the repository's existing convention (mostly English);
  everything written for a person is Portuguese.

The measurable half of this rule is enforced by `scripts/checar_estilo_relatorio.py`
for the literature reports; the rest is judgement, and it applies everywhere.

## Project Goal

ARBOILI is a **reproducible data pipeline** for digital surveillance of arboviruses (dengue, chikungunya) and respiratory syndromes (SARI/influenza, COVID-19) in Brazil, built to support a paper on **multimodal forecasting**. The paper asks whether the proposed multimodal features carry relevant signal — and which are worth including — against simpler approaches, under one target and one set of metrics. News coverage and health bulletins are *instances* of a multimodal feature: they are the mechanism by which the question is answered, not the paper's subject. The repository's primary objective is to collect, transform, and publish a multi-source dataset linking:

- **Epidemiological case counts** (SINAN/SIVEP official notified cases)
- **Digital search behavior** (Google Trends weekly/monthly search interest)
- **Climate data** (ERA5-Land reanalysis via CDS; optional INMET station ZIPs)
- **Health bulletins** (Brazilian Ministry of Health PDFs)
- **News articles** (EBC/Agência Brasil press coverage)

All analyses are stratified by Brazilian federative unit (27 UFs: 26 states + DF) and aligned temporally for surveillance modeling.

---

## Directory Tree

```
arbovirus-surveillance-data/
├── AGENTS.md                             ← this file (canonical agent context)
├── CLAUDE.md                             ← pointer → AGENTS.md (Claude Code)
├── README.md                             ← human-facing project description
├── article.pdf                           ← final research article
│
├── notebooks/
│   ├── data_collection.ipynb             ← main orchestration notebook (run this)
│   ├── sinan_pipeline.ipynb              ← step-by-step SINAN transform + lit checks
│   ├── climate_pipeline.ipynb            ← step-by-step climate UF×EW + lit checks
│   ├── gtrends_pipeline.ipynb            ← step-by-step GT search EW keys + lit checks
│   ├── gtrends_related_pipeline.ipynb    ← step-by-step GT related monthly (partial OK)
│   ├── news_pipeline.ipynb               ← corpus + braço 01 steps + exploratory SINAN read
│   ├── news_embeddings_pipeline.ipynb    ← braço 02: the bracket, pooling, braço-01-vs-02 read
│   └── news_topics_pipeline.ipynb        ← braço 03: tokenizer, k sweep, topic→term read
│
├── data/
│   ├── epidemiological/
│   │   ├── SINAN/                        ← DENGBR14–26.csv (2014–2026 present; 2010–2013 absent)
│   │   │   ├── SINAN_dengue_cases.parquet    ← transform sinan (595,061 rows)
│   │   │   └── SINAN_dengue_cases.csv.gz
│   │   ├── SIVEP/                        ← SARI case data (ABSENT; R-only, no Python collector)
│   │   ├── Arbo_SARI_disease_table.csv   ← merged arbovirus + SARI (ABSENT; R merge not run)
│   │   └── br_federative_units.csv       ← 27-row UF reference (CODE, NAME, ABBREVIATION, REGION)
│   │
│   ├── google_trends/
│   │   ├── GoogleTrends_search.csv       ← 5-year weekly search index, 27 UF + BR (~6.4 MB)
│   │   ├── GoogleTrends_search_EW.*      ← transform gtrends output (216,720 rows) ✓ complete
│   │   ├── GoogleTrends_related_topic.csv← monthly related topics 2020+ (OUR extract; PARTIAL, all-blank)
│   │   ├── GoogleTrends_related_query.csv← monthly related queries 2020+ (OUR extract; PARTIAL)
│   │   ├── GoogleTrends_related_*_monthly.* ← transform gt-related outputs (seed + our extract, `source` column)
│   │   ├── popular_terms.csv             ← controlled vocabulary: diseases + symptoms in PT
│   │   ├── manifest_search.csv           ← extraction progress log (840 requests, complete)
│   │   └── manifest_related.csv          ← extraction progress log (resumable, partial)
│   │
│   ├── external/
│   │   └── zenodo_17102575/              ← FROZEN SEED: Borges et al. published dataset (CC BY 4.0)
│   │       ├── GoogleTrends_related_{topic,query}.csv ← 4 diseases × 28 geos, 2020-01..2025-03
│   │       ├── Arbo_SARI_disease_table.csv            ← final merged panel (2009-04..2025-03)
│   │       ├── SIVEP_cases.csv.gz / SINAN_chik_cases.csv.gz
│   │       ├── README.md                 ← provenance, checksums, caveats — read before use
│   │       └── checksums.sha256          ← immutable; never point a collector out_dir here
│   │
│   ├── climate/
│   │   ├── br_municipalities.csv         ← IBGE mun→UF + pop + centroids (committed)
│   │   ├── era5/                         ← Zenodo parquets + ARCO/CDS fallbacks
│   │   │   ├── zenodo/<coverage>/*.parquet
│   │   │   ├── arco/era5_arco_YYYYMM.nc
│   │   │   ├── cds/…                     ← only if backends includes cds
│   │   │   ├── ERA5_UF_EW.parquet        ← transform climate output (18,036 rows) ✓ complete
│   │   │   └── manifest.csv
│   │   └── inmet/                        ← optional INMET annual station ZIPs (ABSENT)
│   │
│   ├── bulletins/
│   │   ├── 2019/ … 2026/                 ← 204 bulletin PDFs (raw; no parser)
│   │   ├── manifest.csv                  ← crawl index
│   │   └── failures.csv
│   │
│   ├── news/
│   │   ├── reference/
│   │   │   └── lexico_dengue.yaml        ← braço 01 lexicon (versioned; editing it invalidates 02/03 comparison)
│   │   └── dengue/
│   │       ├── state.json                ← scraping cursor/metadata
│   │       ├── manifest.jsonl            ← article index (one JSON per line)
│   │       ├── listings/                 ← raw search result HTML
│   │       └── articles/                 ← saved article HTML (4,569 files)
│   │
│   └── pipeline/news/                    ← news transform outputs (all braços)
│       ├── EBC_dengue_text.parquet       ← frozen corpus (transform news-text)
│       └── EBC_dengue_lexicon_EW.parquet ← braço 01 features (transform news-lexicon)
│
├── src/
│   ├── common.py                         ← ExtractResult dataclass (shared return type)
│   ├── config.py                         ← config.yml loader, shared by collection & pipeline
│   │
│   ├── collection/                       ← extraction modules (raw data in, nothing transformed)
│   │   ├── cli.py                        ← `arboili` CLI entry point, wraps every extractor
│   │   ├── epidemiological/
│   │   │   └── sinan_dengue.py           ← downloads SINAN CSVs from MoH S3
│   │   ├── google_trends/
│   │   │   ├── gtrends_api.py            ← pytrends wrapper + helpers
│   │   │   ├── extract_gt_search.py      ← 5-year weekly search index extractor
│   │   │   └── extract_gt_related.py     ← monthly related topics & queries extractor
│   │   ├── climate/
│   │   │   ├── download_era5_data.py     ← orchestrator Zenodo → ARCO → CDS
│   │   │   ├── era5_zenodo.py / era5_arco.py / era5_cds.py
│   │   │   └── download_inmet_data.py    ← INMET annual ZIP downloader (optional)
│   │   ├── bulletins/
│   │   │   └── download_boletins.py      ← MoH bulletin PDF scraper
│   │   └── ebc/
│   │       ├── scraper.py                ← EBC/Agência Brasil news scraper
│   │       ├── http_client.py            ← HTTP session + retry logic
│   │       ├── models.py                 ← Article, State dataclasses
│   │       ├── parsers.py                ← HTML parsing utilities
│   │       └── storage.py                ← file I/O + manifest management
│   │
│   └── pipeline/                         ← data transformation modules (post-collection)
│       ├── epiweek.py                    ← shared Sunday-anchored epidemiological week
│       ├── sinan/                        ← SINAN case-level CSVs → weekly case series
│       │   ├── README.md                 ← data-flow & methodology write-up (paper material)
│       │   ├── spec.py / steps.py / transform.py / integrity.py
│       │   └── epiweek.py                ← re-exports shared floor_to_sunday
│       ├── climate/                      ← Zenodo+ARCO → UF × epi-week features
│       │   ├── README.md                 ← pop-weights, units, rainy-day threshold
│       │   └── spec.py / steps.py / transform.py / integrity.py
│       ├── google_trends/                ← GT search thin rename/validate
│       │   ├── README.md
│       │   └── spec.py / steps.py / transform.py / integrity.py
│       └── news/                         ← news representations (three parallel braços)
│           ├── README.md                 ← methods write-up: corpus, braços 01–03, measured facts
│           ├── common.py                 ← shared extraction + normalization (no HTML re-parsed downstream)
│           ├── corpus.py                 ← shared article-set gates + geo scoping (braços must not import each other)
│           ├── text/                     ← frozen corpus: HTML → text + Sunday EW
│           ├── lexicon/                  ← braço 01: PT-BR lexicon + rules → EW × (BR + UF)
│           ├── embeddings/               ← braço 02: 6 frozen encoders → per-article + pooled
│           └── topics/                   ← braço 03: tomotopy DMR → EW × (BR + UF) × topic
│
├── notes/                                ← research-path tracker (not paper prose; see notes/README.md)
│   ├── 00-protocolo-comparacao.md        ← the comparison protocol (the conditions it fixes)
│   ├── 01-lexico-regras.md … 05-llm-forecaster.md
│   └── ideias-soltas.md
│
├── scripts/
│   ├── build_muni_reference.py         ← regenerates br_municipalities.csv
│   └── resume_gt_related.sh            ← GT-related resume wrapper (backoff + TLS cert)
│
├── tests/
│   ├── fixtures/{sinan,climate,google_trends,news}/
│   └── pipeline/{sinan,climate,google_trends,news}/
│
└── r (original)/                       ← legacy R chain; not required for Python products
    ├── functions/
    │   ├── fun.R
    │   ├── getGraph2.R
    │   ├── getTopQueries2.R
    │   └── getTopTopics2.R
    └── scripts/
        ├── 1_extract_data.R
        ├── 2_transform_sinan_data.R      ← superseded by `transform sinan`
        ├── 2_1_transform_sivep_data.R    ← SIVEP SARI; input data absent here
        ├── 3_extract_GT_api.R            ← original R version of GT search extraction
        ├── 3_1_extract_related_search_GT_api.R
        ├── 4_prepare_final_disease_table.R ← merges all sources into Arbo_SARI_disease_table.csv (not run)
        └── align_gtrends_curve.R         ← temporal alignment of GT curves
```

---

## Checkout State (snapshot: 2026-10-13)

What is actually on disk versus configured. Re-verify before quoting numbers.

| Product | State | Detail |
|---------|-------|--------|
| `SINAN_dengue_cases.parquet` (+ `.csv.gz`) | ✅ **ready** | 595,061 rows, 13 files (2014–2026), weeks 2013-07-28 → 2026-08-30, 17.5 s. 2026 is a partial year. 2010–2013 not downloaded. |
| `ERA5_UF_EW.parquet` (+ `.csv.gz`) | ✅ **ready** | 18,036 rows, 666 epi-weeks (2013-12-29 → 2026-09-27), 27 UFs, `source` ∈ {zenodo, arco}. ~17 GB of raw ERA5 on disk. |
| `GoogleTrends_search_EW.parquet` (+ `.csv.gz`) | ✅ **ready** | 216,720 rows, 258 weeks (2020-01-26 → 2024-12-29), 27 UF + BR. 840/840 requests `ok`. |
| `GoogleTrends_related_*_monthly.*` | ✅ **ready (two sources)** | Built by concatenating the frozen seed with our own extract; every row carries `source` ∈ {`zenodo`, `pytrends`} and the seed wins on overlap. Our extract alone is still partial (~20%, only *Dengue*, 23 of 28 geos — SC/SE/SP/TO/BR missing) and its related-*topics* requests return blank titles for every request, so the seed is the only topic data. Re-run `transform gt-related` as `gt-related` collection progresses. |
| Frozen seed `data/external/zenodo_17102575/` | ✅ **ready** | Borges et al. published dataset (Zenodo, CC BY 4.0, 2025-09-11). Supplies `GoogleTrends_related_{topic,query}` (4 diseases × 28 geos, 2020-01..2025-03), `Arbo_SARI_disease_table.csv`, `SIVEP_cases.csv.gz`, `SINAN_chik_cases.csv.gz`. Immutable — read its README before use. |
| `Arbo_SARI_disease_table.csv` | 🟡 **in seed only** | The published panel (23,268 rows, 831 weeks, 2009-04-19 → 2025-03-16) is on disk under `data/external/`, but the R merge that builds it here (`4_prepare_final_disease_table.R`) still has not been run. |
| SIVEP / SARI | 🟡 **in seed only** | No `data/epidemiological/SIVEP/`, no Python collector (R-only, `2_1_transform_sivep_data.R`). The published `SIVEP_cases.csv.gz` is in the seed. |
| Chikungunya | 🟡 **in seed only** | Parameterised in `spec.py`; no `CHIKBR*` files and no collector. The published `SINAN_chik_cases.csv.gz` is in the seed (note: 34% of its rows have no `ew_recorded`). |
| INMET station ZIPs | ❌ **absent** | Optional; not an input to `transform climate`. |
| Bulletins | 🟡 raw | 204 PDFs, 2019–2026. No text extraction. |
| EBC news (raw) | 🟡 raw | 4,569 article HTML files for query `dengue`. |
| `EBC_dengue_text.parquet` (+ `.csv.gz`) | ✅ **ready** | 4,569 articles, 973 weeks (2002-02-17 → 2026-09-13), eras b=2,628 / c=1,941, 45 s. 3 pages saved without a body; 171 Spanish. `lang_guess` separates Spanish from not-Spanish only, so the **180 English articles (Agência Brasil's English edition) are labelled `pt`** and pass the language gate — a protocol-00 open item, surfaced by braço 03. |
| `EBC_dengue_lexicon_EW.parquet` (+ `.csv.gz`) | ✅ **ready** | 5,152 rows, 965 weeks × 28 locations, 4,369/4,569 articles, 6 s. Braço 01. |
| `EBC_dengue_embeddings_article.parquet` | ✅ **ready** | 4,369 rows × 8 cols, 12.6 MB. Braço 02's base configuration, per article, 768-wide L2-normalized. Needs `--extra embeddings` to reproduce; 1,704/4,369 (39.0%) exceed the 512-token window and are truncated. |
| `EBC_dengue_embeddings_EW.parquet` | ✅ **ready** | 5,152 rows, 965 weeks × 28 locations, 8.7 MB, 654.9 s on CPU. Braço 02 pooled. Article set, week range and per-UF counts are identical to braço 01's — the conditions the comparison fixes held. `emb_std` was **removed, not repaired**: for L2-normalized vectors it is an exact function of the mean (`‖std‖² = 1 − ‖mean‖²`, measured to 1.6e-06), so it carried no information the mean did not already carry. |
| `EBC_dengue_embeddings_<variant>_{article,EW}.parquet` | ✅ **ready** | The bracket's other five configurations — same 4,369 / 5,152 row counts and same 8 / 4 columns each, written by `--variant all` in 92.1 min: `bertimbau_whitening` (12.6 / 8.7 MB, 570.5 s), `e5_large` (16.7 / 11.4 MB, 2,105.0 s, 1024-wide), `bge_m3` (16.7 / 11.4 MB, 2,029.1 s, 1024-wide, `[CLS]`-pooled), `title_only` (12.5 / 8.6 MB, 29.8 s, truncates nothing — longest title 35 tokens), `serafim_title` (12.6 / 8.6 MB, 136.5 s, 128-token window). Read as a range, not a point: a single configuration would make a null result uninterpretable. |
| `EBC_dengue_topics_EW.parquet` (+ `.csv.gz`) | ✅ **ready** | 77,280 rows = 5,152 (EW × location) groups × 15 topics, 965 weeks × 28 locations, 221.3 s on CPU. Braço 03, tomotopy DMR. Needs `--extra topics` to reproduce. **k=15 selected by coherence (0.7510)**; the 5,152 groups are identical to braço 02's — the conditions the comparison fixes held. |
| `EBC_dengue_topics_meta.parquet` (+ `.csv.gz`) | ✅ **ready** | 225 rows = 15 topics × 15 terms. What each topic *is*; not optional. |
| `EBC_dengue_topics_sweep.parquet` (+ `.csv.gz`) | ✅ **ready** | 5 rows, one per candidate k with its coherence and `ll_per_word`. The evidence for choosing 15. |

Tests: `uv run pytest` → 286 passed, 4 failed, 0 skipped. The 4 failures are all in
`tests/pipeline/sinan/test_integrity.py` and are pre-existing: the on-disk SINAN
series covers 2014–2026, while those tests assert ≥15 complete years from 2010.
They read a generated artefact and no news module is involved — re-run
`arboili transform sinan` against a 2010+ download, or relax the assertion.

### Resuming Google Trends related

The extraction is long (~18k requests, ~25 h at `sleep: 5`) and Google rate-limits
aggressively. It saves after every request and exits cleanly on HTTP 429. Use the
wrapper, which re-invokes it with exponential backoff:

```bash
scripts/resume_gt_related.sh        # run in its own terminal; appends to logs/gt-related.log
```

**TLS caveat (macOS, corporate proxy).** This machine sits behind a
TLS-inspecting proxy, so Python's bundled `certifi` store rejects Google with
`CERTIFICATE_VERIFY_FAILED: self-signed certificate in certificate chain`. The
wrapper exports `SSL_CERT_FILE` / `REQUESTS_CA_BUNDLE` pointing at
`logs/macos-ca-bundle.pem` (a keychain export; `logs/` is gitignored) and
rebuilds it from the system keychains if missing. Any ad-hoc pytrends run needs
the same two variables, or it will fail the same way.

---

## Data Sources & Their Concerns

### 1. SINAN — Epidemiological Cases
- **Source**: Brazilian Ministry of Health S3 bucket
- **URL pattern**: `https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/SINAN/Dengue/csv/DENGBR<YY>.csv.zip`
- **Coverage**: configured 2010–2026; **2014–2026 present on disk** (13 files, `DENGBR14.csv`–`DENGBR26.csv`, ~5.8 GB). 2010–2013 were not on the S3 mirror at download time.
- **Diseases**: Dengue, Chikungunya (separate datasets). Only dengue exists in this checkout.
- **Output**: `data/epidemiological/SINAN/*.csv` → `uv run arboili transform sinan` (Python) or `r (original)/scripts/2_transform_sinan_data.R` (legacy; its input glob does not match the downloaded filenames)
- **Concerns**:
  - S3 availability varies; run the smoke-test cell in `data_collection.ipynb` to probe live years
  - Raw files are case-level (one row per patient); aggregation to weekly/state-level is done by the transform
  - SIVEP data (SARI hospitalizations) is processed separately via `2_1_transform_sivep_data.R`; not collected here

### 2. Google Trends — Search Index
- **Source**: pytrends (unofficial Google Trends API, no key required)
- **Coverage**: 5-year rolling window ending 2024-12-31; weekly granularity
- **Scope**: 27 UFs + national (BR), diseases + symptom terms
- **Terms**: Defined in `data/google_trends/popular_terms.csv` (Portuguese names + Freebase topic IDs)
- **Output**: `data/google_trends/GoogleTrends_search.csv` (~6.4 MB) — **complete** (840/840 requests); transform product `GoogleTrends_search_EW.*` has 216,720 rows over 258 weeks
- **Concerns**:
  - Google Trends values are relative (0–100 scale, normalized per request window)
  - Rate limiting: HTTP 429 is common; extraction sleeps 2s per request (~3–5 min total)
  - Must use Freebase topic IDs (`/m/XXXXX`) for disease terms, not free text — see `popular_terms.csv`
  - Values are filled with 0 for (date, location, topic) combinations with no data
  - Resumable: manifest tracks progress, safe to re-run

### 3. Google Trends — Related Topics & Queries
- **Source**: pytrends `related_topics()` and `related_queries()`, **plus** the frozen seed (see below)
- **Coverage**: Monthly from 2020-01 to present (window grows monthly; 81 months as of 2026-10)
- **Scope**: 27 UFs + BR, diseases (dengue, chikungunya, influenza, COVID-19). Iterated disease-first, so all of Dengue completes before Chikungunya starts.
- **Output**: `GoogleTrends_related_topic.csv` + `GoogleTrends_related_query.csv` (our extract, still partial) → `GoogleTrends_related_*_monthly.*`, which concatenates our extract with the seed
- **Two sources, one table.** `transform gt-related` reads both our extract and
  `data/external/zenodo_17102575/` (the published Borges et al. dataset), tags
  every row with a `source` column, and keeps **one row per group key with the
  seed winning** (`spec.SOURCE_PRECEDENCE`). The seed covers 4 diseases × 28
  geos for 2020-01..2025-03; our extractor covers only the tail. Because the two
  used different clients (R `gtrendsAPI` vs pytrends), they disagree — over the
  8,476 shared keys, 63% match exactly and the median difference is 1 point in
  100. Consequence to disclose in the paper: **the Dengue series changes client
  at 2025-04**. `--no-seed` uses our extract alone.
- **Concerns**:
  - Our own extractor would need ~18,100 requests (4 diseases × 28 geos × 81
    months × 2 types) at 5s sleep ≈ **25 h**, and it grows every month. Because
    the seed covers 2020-01..2025-03, `sources.gt_related.start_month` is set to
    **`2025-04`** — do not revert it without also removing the seed, or the
    collector will spend ~15 h re-fetching months already held.
  - Highly resumable — saves after every successful request; safe to interrupt
  - HTTP 429 triggers a full save + graceful exit; restart from where it left off (use `scripts/resume_gt_related.sh`)
  - Related *topics* have returned empty titles for **every** request our
    extractor has made (verified again 2026-11-01), so the seed is the only
    source of topic data in the project; *queries* is the useful signal from ours
  - Needs the TLS trust-store workaround (see **Checkout State**) or every request fails with `CERTIFICATE_VERIFY_FAILED`
  - The seed is the only place the related-topics product exists at all; if the
    `topics` table comes out empty, the seed path in `config.yml` is wrong or the
    seed was removed

### 4. Climate — ERA5 family (Zenodo → ARCO → CDS) + INMET (optional)
- **Primary (fastest)**: Zenodo ERA5-Land municipality daily parquets (HTTP, no key)
  - 1950–2022: doi:10.5281/zenodo.10036212
  - 2025: doi:10.5281/zenodo.18257037
- **Fallback**: Google ARCO-ERA5 public Zarr (`gs://gcp-public-data-arco-era5`, anon) for gap years (2023–2024, …) — ERA5 0.25°, not Land
- **Last resort**: Copernicus CDS (`cdsapi`, queued; needs `~/.cdsapirc`) — only if `backends` includes `cds`
- **Output**: `data/climate/era5/{zenodo,arco,cds}/…` + combined `manifest.csv` → `ERA5_UF_EW.*` (**complete**: 18,036 rows, 666 epi-weeks, 27 UFs)
- **CLI**: `uv run arboili era5` (alias `climate`); optional `uv run arboili inmet`
- **Concerns**:
  - Zenodo historical files are ~3 GB each (6 dengue vars ≈ 18 GB) — disk space
  - Zenodo has no 2023–2024; ARCO fills those automatically
  - Aggregation to EW×UF: `uv run arboili transform climate` (pop-weighted; see `src/pipeline/climate/README.md`)

### 5. Health Bulletins — Ministry of Health PDFs
- **Source**: `https://www.gov.br/saude/pt-br/centrais-de-conteudo/publicacoes/boletins/epidemiologicos`
- **Coverage**: 2019–2026; **204 PDFs on disk** (upstream count varies with the listing structure, not a fixed weekly cadence)
- **Concerns**:
  - Scraper relies on Plone CMS pagination — can break if MoH restructures the site
  - PDF URLs must be resolved through a chain of redirects (listing → item page → PDF link)
  - Not all entries are dengue-specific; bulletins cover all notifiable diseases
  - Currently not parsed — PDFs are stored raw for future NLP/extraction work

### 6. EBC News Articles — Agência Brasil
- **Source**: EBC search API (`busca.ebc.com.br`)
- **Query**: "dengue" (and optionally other arboviruses)
- **On disk**: 4,569 article HTML files, 46 completed listing pages
- **Concerns**:
  - The scraper saves raw HTML only; text extraction is `arboili transform news-text`
  - Resumable via `state.json` cursor; never re-fetches already-saved articles
  - 1s delay between requests; EBC search results are paginated (100/page)
  - `manifest.jsonl` is append-only — check for duplicates if re-scraping from scratch
  - **Two template generations**, boundary at ~2014 (which coincides with SINAN's
    coverage start). Era B (2002–2014) puts the body in `div.inside` and the *site
    name* in `<h1>`; era C (2014–2026) uses `div.node-conteudo` and the real title
    in `<h1>`. The extractor detects the era per article and records the rule that
    fired. Getting this wrong is silent — see `src/pipeline/news/README.md` §1.
  - Not monolingual: 171 of 4,569 articles (3.7%) are Spanish, concentrated in 2016
    (61, Zika/Olympics) and 2002 (24). The corpus carries a `lang_guess` column.

---

## Key Vocabulary

| Term | Meaning |
|------|---------|
| SINAN | Sistema de Informação de Agravos de Notificação — Brazil's notifiable disease registry |
| SIVEP-Gripe | Sistema de Vigilância Epidemiológica da Gripe — SARI hospitalization registry |
| SARI | Severe Acute Respiratory Infection |
| INMET | Instituto Nacional de Meteorologia — Brazilian weather authority |
| EBC | Empresa Brasil de Comunicação — state news agency (Agência Brasil) |
| Arboviruses | Arthropod-borne viruses: dengue, chikungunya, zika (all in scope) |
| Freebase ID | Google Knowledge Graph topic ID (e.g. `/m/09wsg`) used for unambiguous GT queries |
| GT | Google Trends |
| federative unit | Brazilian state-level administrative unit (26 states + DF = 27 total + BR national) |

---

## Running the Pipeline

The canonical collection entry point is `notebooks/data_collection.ipynb`. Run cells top to bottom:

Each transform also has a required walkthrough notebook under `notebooks/` that unrolls the Python steps on fixtures and documents literature alignment: `sinan_pipeline.ipynb`, `climate_pipeline.ipynb`, `gtrends_pipeline.ipynb`, `gtrends_related_pipeline.ipynb`, `news_pipeline.ipynb` (corpus + braço 01), `news_embeddings_pipeline.ipynb` (braço 02), `news_topics_pipeline.ipynb` (braço 03). The three news notebooks are dev artifacts for the comparison — their closing sections are explicitly **not** the protocol-00 result.

All notebooks declare `metadata.kernelspec.name = "arboili"`. Run `scripts/install_kernel.sh` once after `uv sync` to register it — the `kernel.json` that ships inside the ipykernel wheel uses a bare `python` in `argv`, which editors cannot resolve, so the kernel appears in the picker and immediately disappears. Re-run the script after `uv sync --reinstall-package ipykernel`.

1. **Setup** — creates `data/` subdirectories
2. **SINAN** — downloads yearly dengue CSVs
3. **Google Trends search** — ~5 min
4. **Google Trends related** — ~25 hours (resumable, run overnight; prefer `scripts/resume_gt_related.sh`)
5. **ERA5** — Zenodo bulk + ARCO gap months (no CDS key needed)
6. **Bulletins** — scrapes MoH PDFs
7. **EBC news** — scrapes Agência Brasil articles
8. **Validation** — smoke tests + output inventory

Then run the Python transforms (below) to build the analysis-ready tables. The
legacy R chain (`r (original)/scripts/`, `1_` → `2_` → `3_` → `4_`) is **not**
needed for the Python products: `transform sinan` replaces
`2_transform_sinan_data.R`, and `4_prepare_final_disease_table.R` cannot run
until SIVEP data exists.

All extractors are **idempotent** — safe to re-run. Progress is tracked in `manifest.csv` files per source.

### Transformations

```bash
uv run arboili transform sinan           # SINAN case-level CSVs → weekly case series
uv run arboili transform climate         # ERA5 Zenodo+ARCO → UF × epi-week features
uv run arboili transform gtrends         # GT search → EW-keyed table (alias: gt-search)
uv run arboili transform gt-related      # GT related topics/queries → monthly (partial OK)
uv run arboili transform news-text       # EBC article HTML → the frozen news corpus
uv run arboili transform news-lexicon    # braço 01: lexicon + rules → EW × (BR + UF)
uv run arboili transform news-embeddings # braço 02: the 6-configuration bracket
                                         #   → per-article + pooled tables each; --variant all
                                         #   needs the optional extra: uv sync --extra embeddings
uv run arboili transform news-topics     # braço 03: DMR topics → EW × (BR + UF) × topic
                                         #   needs the optional extra: uv sync --extra topics
```

Shared calendar helper: `src/pipeline/epiweek.py` (`floor_to_sunday`). SINAN
re-exports it from `src/pipeline/sinan/epiweek.py` so older imports keep working.

#### `transform sinan`

Replaces the SINAN half of `r (original)/scripts/2_transform_sinan_data.R` (whose
input glob, `dengue_YYYY.csv.gz`, does not match the `DENGBR<YY>.csv` files the
downloader actually writes). Case counts only; the symptom columns the R script
carries serve a separate analysis and are not part of this series.

On the documented full 17-file corpus it aggregates ~7 GB into about 1.06M rows
(~11 s, peak RSS ~2.1 GB). **In this checkout** (13 files, 2014–2026, ~5.8 GB) it
produces **595,061 rows in ~17.5 s**, spanning onset weeks 2013-07-28 →
2026-08-30; 2026 is a partial calendar year.

Output is keyed by (recorded week, notification week, symptom-onset week, final
classification, state). Notes worth knowing:

- **Epi weeks are Sunday-anchored dates**, matching R's `floor_date(unit="week")`
  — not `YYYYWW` numbers, and *not* polars' `dt.truncate("1w")`, which anchors on
  Monday.
- **`ew_recorded` is null for 2014–2020.** The 2014–2019 exports omit `DT_DIGITA`;
  the 2020 export declares it but leaves every value empty. Matches the article's
  Table 1 footnote. The gap is non-monotonic, so it is declared as a year set in
  `spec.py`, never a threshold.
- **`state_abbrev` holds a real abbreviation** (`SP`, `RJ`), unlike the R script,
  which left the numeric IBGE code under that name.
- **Filter defaults reproduce the R behaviour**: kept records satisfy
  `-180 < (onset − notification) < 1` in days. Both bounds are strict and
  configurable; the article's prose describes only the 180-day rule.

#### `transform climate`

Zenodo municipality-daily ERA5-Land + ARCO 0.25° gap months →
`ERA5_UF_EW.parquet` (+ csv.gz). Population-weighted means using
`data/climate/br_municipalities.csv` (IBGE 2024 estimates + centroids). Physical
features only: temp min/mean/max (°C), precip_tot (mm), rel_humid (%), pressure
(hPa), rainy_days (threshold 0.03 mm), thermal_range. Emits `source` =
`zenodo`/`arco`. No lags. ARCO rows leave `temp_min`/`temp_max` null (daily mean
only in the collected NetCDFs). Methods: `src/pipeline/climate/README.md`.

#### `transform gtrends`

Thin rename/validate of `GoogleTrends_search.csv` → `GoogleTrends_search_EW.*`
(`date`→`ew`, `location`→`state_abbrev`, Sunday check). Keeps BR rows by default.
Methods: `src/pipeline/google_trends/README.md`.

#### `transform gt-related`

Thin reshape of monthly related topics/queries →
`GoogleTrends_related_topic_monthly.*` + `GoogleTrends_related_query_monthly.*`
(`date`→`month`, `location`→`state_abbrev`, `topic_title`→`related_title`).
Grain stays **monthly** (not EW). Partial extracts are supported; blank
`related_title` placeholders are dropped by default. Integrity does not require
full 27-UF coverage until the collector finishes. Methods: same README.

#### `transform news-text` and `transform news-lexicon`

The news pipeline is three **competing representations** of one frozen corpus —
not layers. All three read `EBC_dengue_text.parquet`; none re-parses HTML. Methods,
measured corpus facts and declared limitations: `src/pipeline/news/README.md`.

- `news-text` is the only stage that touches HTML. It is deliberately *eager*
  (`build()` returns a `DataFrame`, not a `LazyFrame`): the cost is parsing 4,569
  files in Python, so there is no query plan to optimise. Output: 4,569 articles,
  973 weeks, 45 s. Columns include `era`, `extractor` and `lang_guess` as
  provenance, because a silent extraction regression is this stage's real risk.
- `news-lexicon` is braço 01: PT-BR lexicon + regex rules → 5,152 rows over
  965 weeks × 28 locations (BR + 27 UFs), 6 s. The lexicon is versioned at
  `data/news/reference/lexico_dengue.yaml`; **editing a term or weight invalidates
  the comparison with braços 02 and 03.**
- `news-embeddings` is braço 02: a **bracket of six unsupervised configurations**
  over one frozen corpus, read as a range rather than a point, because a single
  configuration would leave a null result uninterpretable — "this representation
  loses" could not be separated from "this encoder was too weak". The registry is
  `src/pipeline/news/embeddings/spec.py` (`VARIANTS`, `VARIANT_ORDER`), and every
  entry pins a **commit sha**, never a branch: `bertimbau-mean` (the base),
  `bertimbau-whitening` (the anisotropy correction, Su et al. 2021),
  `e5-large`, `bge-m3`, `title-only` (a configuration that truncates nothing) and
  `serafim-title` (a Portuguese sentence encoder, 128-token window). **The pooling
  is not held constant across encoders**, because for some it is not a choice:
  BGE-M3's dense embedding *is* its `[CLS]` token, so reading it with a mean would
  measure a configuration nobody uses. Each encoder is read as its authors
  published it. Writes **two tables per variant**, because re-encoding is the whole
  cost and re-pooling is seconds; `--variant all` runs all six. Two variants
  (E5, BGE-M3) carry a declared risk: their pretraining cutoff is undocumented, so
  protocol 00's temporal validation is what decides how far their numbers hold. It
  needs the optional extra `embeddings` (`torch` + `transformers`, ~800 MB) —
  without it the stage exits 1 telling you to `uv sync --extra embeddings`; the
  unit tests run either way, because the encoder is injectable. The article set is
  **braço 01's**: same language gate, same disease-term gate, same `UfMatcher`.
  No `emb_std` column: for L2-normalized vectors it is an exact function of the
  mean (`‖std‖² = 1 − ‖mean‖²`), so it was removed rather than repaired.
- `news-topics` (03) fits **tomotopy's DMR** (Mimno & McCallum 2012 — the mechanism
  STM extends) over the frozen corpus with the **period as the document covariate**,
  then publishes the mean topic mixture of each (EW, location). `k` is **selected, not
  configured**: the `k_range` sweep is scored by `c_v` coherence (never perplexity)
  and the whole sweep is written out so the choice is auditable. Writes **three**
  tables — shares, the topic→term meta table that says what a topic *is*, and the
  sweep. It needs the optional extra `topics` (`tomotopy`); without it the stage
  exits 1 telling you to `uv sync --extra topics`, and the unit tests run either way
  because the model is injectable. The article set and geo scoping are **braços
  01/02's**, imported from `news.corpus` — braços must not import each other, so the
  shared gate sits above all three.
- Braços 04/05 (LLM extraction, LLM forecaster) are *corredores por fora*: same
  corpus, different output kind. Notes only, no code. See `notes/04`/`notes/05`.

```bash
uv run pytest                     # unit + integrity tests, runs on committed fixtures
uv run pytest -m integration      # re-runs the integrity checks on the full series
```

---

## Temporal & Geographic Scope

| Source | Configured | On disk / produced | Granularity | Geography |
|--------|-----------|--------------------|-------------|-----------|
| SINAN dengue | 2010–2026 | raw 2014–2026; series 2013-07-28 → 2026-08-30 | yearly files → weekly series (`transform sinan`) | state |
| SIVEP SARI | varies–2024 | **absent** | weekly | state |
| GT search | 2019-12–2024-12 | **complete**: 2020-01-26 → 2024-12-29 | weekly → `transform gtrends` | 27 UF + BR |
| GT related | 2020-01–present | **~7%** (Dengue only) | monthly → `transform gt-related` (partial OK) | 27 UF + BR |
| ERA5 (Zenodo+ARCO) | 2014*–present | **complete**: 2013-12-29 → 2026-09-27 | daily → UF×EW (`transform climate`) | state |
| INMET (optional) | 2000–present | **absent** | daily (station); not in climate transform | station |
| Bulletins | 2019–2026 | 204 PDFs (raw) | weekly (irregular) | national |
| EBC news | varies–present | 4,569 articles (raw) | article-level | national |

\* Climate transform `from_year` defaults to 2014 in `config.yml`; Zenodo bulk files still cover 1950–2022.
