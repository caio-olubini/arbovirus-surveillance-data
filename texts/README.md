# Generated manuscript texts

This folder holds English manuscript drafts grounded in the ARBOILI repository:
collection modules under `src/collection/`, transforms under `src/pipeline/`,
`config.yml`, pipeline READMEs, `articles/README.md`, and `AGENTS.md`.

| File | Intended use | Quality bar |
|------|----------------|-------------|
| `dataset_description.md` | Data Records / appendix-style inventory of sources, products, join keys and caveats | Each family gets prose or multi-row detail at the depth of the climate section (provider, DOI/URL, grain, variables, path, gaps) |
| `processing_pipelines.md` | Methods-style description of collection and transform steps by data family | Match climate §2: named sources, units, aggregation rules, literature already in `articles/`, null/fallback behaviour, output grain |
| `news_embeddings.md` | Justification of the news embeddings representation (braço 02): why dense vectors, why this encoder, why this pooling | Place the method in the literature on embeddings as text features, set each choice against the alternatives of the same type, and state where this instance sits; every DOI verified against Crossref or arXiv |
| `evaluation_methods.md` | Methods §evaluation of the manuscript: the target and its calendar, the rolling origin, the scored windows, the point metrics, the probabilistic metrics with their calibration reading, leakage, and the run record | Every methodological choice stated with its reason and anchored in the forecast-evaluation literature; design parameters named, measured error values kept out; the order follows the evaluator, not the code layout |
| `introduction.md` | Introduction of the manuscript: the burden the forecast serves, what operating systems already read, the two literatures that have not been joined, the question, and the scope of the comparison | Phenomenon stated as fact, the shortfall named, and the contribution given as counts and named sources rather than adjectives; no preview of the paper's own section order; citation markers left to the authors |

Texts are regenerated from repo documentation and measured checkout presence;
they are not a substitute for reading the pipeline READMEs or running the CLI.
Do not invent coverage years, row counts or DOIs beyond what the repository
(and papers under `articles/`) already records. When a product is absent on
disk, say so and still describe the intended pipeline from `config.yml` and
the relevant README or R script. `news_embeddings.md` is the one text whose
citations come from outside the repository; each was resolved through the
Crossref or arXiv API before it was written, and none is carried from memory.

A section may carry a companion `<section>.decisoes.md`: the record of the
arguments the author ratified in it, one entry per argument, with the options
that existed, the cost of each, the reason, and the commit the choice was given
against. That file is Portuguese and append-only; the section stays English. The
`decisoes-do-texto` skill maintains it, and a section whose arguments all sit at
`aberta` there is text no one has signed.
