# Product Recommendation API

A local Python recommendation service for comparing behavioral and item-based signals on retail transactions. The project addresses a practical comparison problem: basket co-occurrence, customer history, product-description similarity, and popularity can produce different recommendations, so the system makes those strategies inspectable through one deterministic API and artifact format.

## What is implemented

- A Python 3.12 CLI for `download`, `prepare`, `build`, `evaluate`, and `serve`.
- A FastAPI read-only service with `/health`, `/recommend`, and `/compare` endpoints.
- Collaborative recommendations from invoice-basket co-occurrence, with an optional customer-history contribution.
- Content recommendations from TF-IDF product-description similarity.
- Popularity recommendations from transaction-line frequency.
- A weighted hybrid ranker that scales component scores and applies configurable collaborative, content, and popularity weights.
- JSON artifacts containing source metadata, preprocessing configuration, item identifiers, strategy names, and ranked results.

The implementation is local and in-memory. It does not require authentication, a database, or an external runtime service. [evidence: recommendation/engine.py] [evidence: recommendation/api.py] [evidence: recommendation/cli.py]

## Setup

The project requires Python 3.12. Install runtime and development dependencies with:

```bash
python -m pip install -r requirements-dev.txt -r requirements.txt
```

The supported dependency versions are pinned in the requirements files and project metadata. [evidence: pyproject.toml] [evidence: requirements.txt] [evidence: requirements-dev.txt]

## Data provenance

The automatic acquisition command downloads the UCI Online Retail dataset without authentication from:

<https://archive.ics.uci.edu/dataset/352/online+retail>

The dataset is identified as CC BY 4.0 and is expected as the `Online Retail.xlsx` workbook. The downloader writes the workbook locally and creates a JSON sidecar containing the source URL, attribution, acquisition timestamp, and filename. Downloaded data should remain outside source control, and dataset terms should be followed; do not publish unredacted customer identifiers. [evidence: recommendation/cli.py] [evidence: project-context-pack]

The implementation requires the documented transaction columns: `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, and `Country`. Positive quantities and non-negative prices are retained during normalization. [evidence: recommendation/engine.py]

## Local execution

Acquire the workbook and build an artifact:

```bash
python -m recommendation.cli download --output 'data/Online Retail.xlsx'
python -m recommendation.cli build 'data/Online Retail.xlsx' --output artifact.json
```

The `prepare` command currently follows the same artifact-writing path as `build`. `evaluate` adds coverage-oriented offline output:

```bash
python -m recommendation.cli prepare 'data/Online Retail.xlsx' --output prepared.json
python -m recommendation.cli evaluate 'data/Online Retail.xlsx' --output evaluation.json
```

Run the API locally:

```bash
python -m recommendation.cli serve 'data/Online Retail.xlsx'
```

Serving binds to `127.0.0.1` by default. [evidence: recommendation/cli.py]

## API

`GET /recommend` accepts `item_id`, an optional strategy, an optional `customer_id`, and a bounded `limit`. Supported strategies are `collaborative`, `content`, `hybrid`, and `popularity`.

`GET /compare` accepts `item_id` and `limit`, and returns one result for each supported strategy. `GET /health` returns service status. Unknown items return not-found responses, unknown strategies return a client error, and invalid query bounds are rejected. Responses contain item IDs and scores, not customer IDs or transaction rows. [evidence: recommendation/api.py]

The scoring behavior is:

- Collaborative: one point for each co-occurrence in a basket, plus one-half point for an item in the supplied customer's history.
- Content: cosine similarity between TF-IDF vectors built from descriptions.
- Popularity: count of transaction lines per item.
- Hybrid: independently scaled component maps combined with weights of 0.45 collaborative, 0.35 content, and 0.20 popularity by default; ties are ordered by ascending item identifier after descending score. [evidence: recommendation/engine.py]

## Verification

The latest supplied gates report successful compilation, dependency validation, Ruff, Mypy, and pytest execution. The pytest result was seven passing tests with one deprecation warning. [evidence: tests/test_all.py] [evidence: project-context-pack]

The tests cover fixture-based signal rankings and item exclusion, customer-history behavior, hybrid weighting and stable ties, API responses and validation, malformed schemas, and CLI artifact/evaluation serialization. They do not exercise a real network download or independently smoke-test `prepare`. [evidence: tests/test_all.py] [evidence: project-context-pack]

Recommended checks are:

```bash
python -m pytest -q
python -m ruff check .
python -m mypy --exclude '^\.factory/' .
```

## Limitations and future work

This is a transparent offline comparison implementation, not a production-scale online learner. The `evaluate` command reports item and recommendation coverage counts rather than ranking-quality metrics such as precision, recall, or ranking loss, so no model-accuracy claim is made. [evidence: recommendation/engine.py] [evidence: project-context-pack]

Known implementation limitations include the following:

- Processing commands create a new timestamp for artifacts rather than propagating the downloader sidecar's acquisition timestamp.
- The download path limits compressed response bytes, but does not check the ZIP member's uncompressed size before reading it into memory.
- Actual download acquisition, extraction, sidecar creation, and `prepare` are not covered by the supplied pytest suite.
- Non-finite numeric values are not explicitly rejected during normalization.
- An all-empty description corpus can cause the TF-IDF vectorizer to raise an empty-vocabulary error.
- `prepare` and `build` currently perform the same operation.

Useful future work is to address those validation and provenance gaps, add network-isolated downloader tests with a mocked archive, add ranking-quality evaluation with a clearly defined offline split, and make preparation and acquisition behavior independently testable. These are proposed improvements, not completed capabilities. [evidence: project-context-pack] 
