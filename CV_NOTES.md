# CV notes

## Truthful role evidence

This project supports evidence-based discussion of work relevant to recommendation systems engineering, machine learning engineering, API engineering, and data engineering. The implementation combines transactional normalization, basket co-occurrence, customer-history scoring, popularity ranking, TF-IDF item similarity, weighted hybrid ranking, JSON artifact generation, and a FastAPI adapter. [evidence: recommendation/engine.py] [evidence: recommendation/api.py] [evidence: recommendation/cli.py]

The repository also demonstrates fixture-based pytest design, request validation, malformed-input handling, deterministic ordering, local data acquisition, and static checks with Ruff and Mypy. [evidence: tests/test_all.py] [evidence: project-context-pack]

## Skills demonstrated

- Recommender-system design: explicitly comparable collaborative, content, popularity, and hybrid strategies.
- Collaborative filtering and basket analysis: invoice co-occurrence plus optional customer-history scoring.
- Content-based retrieval: TF-IDF descriptions with cosine similarity.
- Hybrid ranking: separately scaled component scores, configured weights, and stable tie breaking.
- FastAPI service design: read-only recommendation, comparison, and health endpoints with validation and explicit errors.
- Data ingestion: unauthenticated UCI workbook acquisition, schema checks, normalization, and local JSON metadata.
- Offline evaluation: deterministic coverage-oriented artifact output, without claiming model accuracy.
- Test design: tiny fixtures, in-process API testing, malformed schema checks, and expected algorithmic behavior. [evidence: recommendation/engine.py] [evidence: recommendation/api.py] [evidence: recommendation/cli.py] [evidence: tests/test_all.py]

## Interview talking points

- Why expose multiple strategies? Basket behavior, customer history, description similarity, and popularity represent different evidence sources; a comparison endpoint makes their outputs inspectable rather than hiding them behind one ranker.
- Why use deterministic ordering? Stable identifier tie breaking makes fixture expectations and serialized artifacts reproducible.
- Why keep the service local and in-memory? The project is designed for transparent offline comparison without credentials, a database, or external runtime services; the trade-off is that production-scale capacity is not demonstrated.
- How is the hybrid formed? Each component score map is scaled by its maximum, then combined with configured collaborative, content, and popularity weights.
- What would be important before production? Propagating acquisition provenance, checking uncompressed archive-member size before reading it, adding ranking-quality metrics, and expanding acquisition and preparation tests. [evidence: recommendation/engine.py] [evidence: project-context-pack]

## Challenges and trade-offs

The implementation balances a compact local workflow against operational completeness. It validates workbook structure and input size, but the download path does not bound the ZIP member before loading it. It records provenance fields, but processing commands synthesize an artifact timestamp rather than reading the downloader sidecar timestamp. It reports coverage-oriented evaluation output, but not precision, recall, or ranking quality. [evidence: recommendation/cli.py] [evidence: project-context-pack]

The current code also leaves two edge cases for future hardening: non-finite numeric values are not explicitly rejected, and an all-empty description corpus can trigger an empty-vocabulary error in the TF-IDF vectorizer. `prepare` and `build` currently share the same behavior, and the supplied tests do not exercise a real download or independently test preparation. [evidence: recommendation/engine.py] [evidence: project-context-pack]

## Description options

- Built a deterministic local retail recommendation API comparing basket/customer-history collaborative signals, TF-IDF content retrieval, popularity, and weighted hybrid ranking.
- Implemented an inspectable FastAPI and CLI workflow for preparing UCI Online Retail data, generating ranked JSON artifacts, and comparing recommendation strategies.
- Developed fixture-tested recommendation components and a read-only API with deterministic ranking, validation, and local provenance metadata.

These descriptions intentionally omit claims about accuracy, latency, scale, deployment, or business impact because the supplied evidence does not establish them. [evidence: tests/test_all.py] [evidence: project-context-pack]

## Bullet options

- Implemented basket co-occurrence, customer-history, popularity, TF-IDF similarity, and weighted hybrid recommendation strategies in a local Python service. [evidence: recommendation/engine.py]
- Exposed recommendation and strategy-comparison results through FastAPI with request bounds and explicit unknown-item and unknown-strategy handling. [evidence: recommendation/api.py]
- Built a CLI that acquires the unauthenticated UCI Online Retail workbook, validates input, and serializes ranked JSON artifacts with source metadata. [evidence: recommendation/cli.py]
- Verified deterministic rankings, hybrid weighting, API behavior, malformed schemas, and local artifact generation with pytest fixtures and in-process requests. [evidence: tests/test_all.py]
- Applied Ruff and Mypy checks successfully in the supplied objective evidence. [evidence: project-context-pack]

Dataset attribution: UCI Online Retail, CC BY 4.0: <https://archive.ics.uci.edu/dataset/352/online+retail>. Downloaded inputs should be handled according to the dataset terms and should not be published with unredacted customer identifiers. [evidence: project-context-pack]
