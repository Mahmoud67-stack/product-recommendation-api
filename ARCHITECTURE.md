# Architecture

## Components

The repository is a single Python 3.12 application with local files and deterministic in-memory state.

- `recommendation/engine.py` normalizes workbook rows, validates the required schema, removes non-positive quantities and negative prices, and constructs item, basket, customer-history, popularity, and TF-IDF similarity structures. It exposes component scores, hybrid ranking, JSON artifact generation, and coverage-oriented evaluation.
- `recommendation/cli.py` provides acquisition, preparation/build, evaluation, and serving commands. It validates repository-relative paths, reads Excel with pandas, writes JSON, and starts Uvicorn on localhost by default.
- `recommendation/api.py` adapts an already-built recommender to FastAPI. It validates query parameters and maps unknown strategies and items to explicit HTTP errors.
- `tests/test_all.py` supplies small in-memory fixtures and in-process API tests rather than depending on the external dataset for algorithm tests. [evidence: recommendation/engine.py] [evidence: recommendation/cli.py] [evidence: recommendation/api.py] [evidence: tests/test_all.py]

## Data flow

The acquisition flow downloads the UCI Online Retail ZIP without authentication, selects an Excel workbook, writes it locally, and writes a metadata sidecar. The preparation flow reads an Excel workbook, checks the required columns and input size, normalizes rows, and builds the in-memory recommender. The artifact flow ranks each known item under each strategy and serializes metadata, item IDs, strategy names, preprocessing settings, weights, and ranked recommendations. [evidence: recommendation/cli.py] [evidence: recommendation/engine.py]

Within the engine, invoice lines are grouped into sets for basket co-occurrence. Customer IDs are used to build customer item histories, while popularity counts item occurrences. Product descriptions are vectorized with TF-IDF and compared with cosine similarity. Recommendation candidates are ranked by descending score and then ascending item identifier, which makes ties deterministic. [evidence: recommendation/engine.py]

The API receives an item identifier and strategy request, calls the in-memory engine, and returns ranked item IDs and floating-point scores. The optional customer identifier affects collaborative scoring only; API responses do not serialize customer identifiers or transaction rows. [evidence: recommendation/api.py] [evidence: recommendation/engine.py]

## Control flow

For `/recommend`, FastAPI first validates the required item ID and limit bounds. The adapter checks the strategy name, invokes the selected engine path, and returns a typed result or an explicit error for an unknown item. `/compare` invokes every supported strategy for the same item and returns the resulting list. The CLI's `serve` command constructs the engine before handing the application to Uvicorn. [evidence: recommendation/api.py] [evidence: recommendation/cli.py]

The hybrid path obtains the three component maps, scales each by its maximum value, applies the configured weights, and ranks the union of candidate identifiers. The supplied default weights are collaborative 0.45, content 0.35, and popularity 0.20. [evidence: recommendation/engine.py]

## Engineering decisions and trade-offs

The design favors inspectability over model complexity. Separate score maps make the behavioral, item-based, and popularity signals directly comparable, while a weighted hybrid provides a simple way to combine them. In-memory structures avoid database and service configuration, which keeps local execution and fixture testing small and reproducible, but they are not a demonstrated production-scale serving design. [evidence: recommendation/engine.py] [evidence: project-context-pack]

Stable sorting by identifier is used as a deterministic tie breaker. JSON artifacts retain provenance and preprocessing settings so a locally generated result can be inspected alongside its input path and strategy configuration. The current implementation records an artifact timestamp when processing starts; it does not yet propagate the downloader's acquisition timestamp, so provenance is incomplete. [evidence: recommendation/engine.py] [evidence: recommendation/cli.py] [evidence: project-context-pack]

The API is read-only and defaults to localhost. Safe relative-path checks, workbook-extension checks, input-size checks, query validation, and omission of raw transaction data reduce accidental exposure in the intended local workflow. The download implementation still reads a ZIP member before checking its uncompressed size, so the bounded-input protection is incomplete. [evidence: recommendation/cli.py] [evidence: recommendation/api.py] [evidence: project-context-pack]

## Alternatives considered by the implementation

The implemented comparison is between basket/customer-history collaborative signals, content-based retrieval, popularity, and their weighted hybrid. A more complex learned ranker, persistent feature store, or external recommendation service would add operational and evaluation complexity that this local comparison project does not implement. No claim is made that the chosen approach is more accurate; the trade-off is transparency and testability versus production-scale modeling and serving. [evidence: project-context-pack]

## Verification and known gaps

The supplied objective evidence reports successful compilation, dependency validation, Ruff, Mypy, and pytest. The tests cover algorithm behavior, API validation, malformed schema handling, and local artifact serialization. They do not invoke a real download, verify extraction and sidecar creation through the downloader, or independently exercise `prepare`. [evidence: tests/test_all.py] [evidence: project-context-pack]

Additional known gaps are that coverage output is not a ranking-quality benchmark, non-finite numeric values are not explicitly rejected, an all-empty description corpus can produce a TF-IDF empty-vocabulary error, and `prepare` currently aliases the `build` behavior. [evidence: recommendation/engine.py] [evidence: project-context-pack]
