"""Small deterministic recommendation engine."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

REQUIRED = {
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
}
STRATEGIES = ("collaborative", "content", "hybrid", "popularity")
DEFAULT_WEIGHTS = {"collaborative": 0.45, "content": 0.35, "popularity": 0.20}


def normalize(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for row in rows:
        missing = REQUIRED - set(row)
        if missing:
            raise ValueError("missing columns: " + ", ".join(sorted(missing)))
        try:
            quantity = float(row["Quantity"])
            price = float(row["UnitPrice"])
        except (TypeError, ValueError) as exc:
            raise ValueError("Quantity and UnitPrice must be numeric") from exc
        if quantity <= 0 or price < 0 or not str(row["StockCode"]).strip():
            continue
        result.append(
            {
                **row,
                "StockCode": str(row["StockCode"]).strip(),
                "Description": str(row["Description"]).strip(),
                "Quantity": quantity,
                "UnitPrice": price,
                "CustomerID": str(row["CustomerID"]).strip(),
                "InvoiceDate": str(row["InvoiceDate"]).strip(),
            }
        )
    return result


def _validate_weights(weights: dict[str, float]) -> dict[str, float]:
    expected = {"collaborative", "content", "popularity"}
    if set(weights) != expected:
        raise ValueError("weights must include collaborative, content, and popularity")
    cleaned: dict[str, float] = {}
    for key in expected:
        try:
            value = float(weights[key])
        except (TypeError, ValueError) as exc:
            raise ValueError("weights must be numeric") from exc
        if value < 0:
            raise ValueError("weights must be nonnegative")
        cleaned[key] = value
    return cleaned


class Recommender:
    def __init__(
        self,
        rows: Iterable[dict[str, Any]],
        weights: dict[str, float] | None = None,
        input_path: str = "",
        acquired_at: str | None = None,
    ):
        self.rows = normalize(rows)
        self.weights = _validate_weights(weights or dict(DEFAULT_WEIGHTS))
        self.input_path = input_path
        self.acquired_at = acquired_at or datetime.now(timezone.utc).isoformat()
        self.items = sorted({r["StockCode"] for r in self.rows})
        self.descriptions = {r["StockCode"]: r["Description"] for r in self.rows}
        self.popularity = Counter(r["StockCode"] for r in self.rows)
        self.baskets: dict[str, set[str]] = defaultdict(set)
        self.customers: dict[str, set[str]] = defaultdict(set)
        for row in self.rows:
            self.baskets[str(row["InvoiceNo"])].add(row["StockCode"])
            if row["CustomerID"] not in {"", "nan", "None"}:
                self.customers[row["CustomerID"]].add(row["StockCode"])
        corpus = [self.descriptions[i] for i in self.items]
        if corpus:
            vectorizer = TfidfVectorizer()
            matrix = vectorizer.fit_transform(corpus)
            sims = cosine_similarity(matrix)
            self._content: dict[str, dict[str, float]] = {}
            for i, item in enumerate(self.items):
                self._content[item] = {
                    self.items[j]: float(sims[i, j]) for j in range(len(self.items)) if j != i
                }
        else:
            self._content = {}

    @staticmethod
    def _rank(scores: dict[str, float], limit: int) -> list[dict[str, Any]]:
        ranked = sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:limit]
        return [{"item_id": item, "score": round(score, 8)} for item, score in ranked]

    def popularity_scores(self, exclude: str = "") -> dict[str, float]:
        return {i: float(n) for i, n in self.popularity.items() if i != exclude}

    def collaborative_scores(self, item: str, customer_id: str | None = None) -> dict[str, float]:
        scores: dict[str, float] = defaultdict(float)
        for basket in self.baskets.values():
            if item in basket:
                for candidate in basket - {item}:
                    scores[candidate] += 1.0
        if customer_id:
            for candidate in self.customers.get(customer_id, set()) - {item}:
                scores[candidate] += 0.5
        return dict(scores)

    def content_scores(self, item: str) -> dict[str, float]:
        return dict(self._content.get(item, {}))

    @staticmethod
    def _scale(scores: dict[str, float]) -> dict[str, float]:
        maximum = max(scores.values(), default=0.0)
        return {k: (v / maximum if maximum else 0.0) for k, v in scores.items()}

    def recommend(
        self,
        item: str,
        strategy: str = "hybrid",
        limit: int = 10,
        customer_id: str | None = None,
    ) -> list[dict[str, Any]]:
        if strategy not in STRATEGIES:
            raise ValueError("unknown strategy: " + strategy)
        if item not in self.items:
            raise KeyError(item)
        parts = {
            "collaborative": self.collaborative_scores(item, customer_id),
            "content": self.content_scores(item),
            "popularity": self.popularity_scores(item),
        }
        if strategy == "collaborative":
            scores = parts["collaborative"]
        elif strategy == "content":
            scores = parts["content"]
        elif strategy == "popularity":
            scores = parts["popularity"]
        else:
            candidates = set().union(*parts.values())
            scaled = {name: self._scale(value) for name, value in parts.items()}
            scores = {
                i: sum(self.weights[name] * scaled[name].get(i, 0.0) for name in self.weights)
                for i in candidates
            }
        return self._rank(scores, max(1, min(limit, 100)))

    def evaluate(self, limit: int = 5) -> dict[str, Any]:
        coverage: dict[str, int] = {}
        for strategy in STRATEGIES:
            nonempty = 0
            for item in self.items:
                if self.recommend(item, strategy, limit):
                    nonempty += 1
            coverage[strategy] = nonempty
        return {
            "item_count": len(self.items),
            "row_count": len(self.rows),
            "nonempty_recommendations": coverage,
        }

    def artifact(self) -> dict[str, Any]:
        ranked: dict[str, dict[str, list[dict[str, Any]]]] = {}
        for item in self.items:
            ranked[item] = {
                strategy: self.recommend(item, strategy, 10) for strategy in STRATEGIES
            }
        return {
            "metadata": {
                "source_url": "https://archive.ics.uci.edu/dataset/352/online+retail",
                "attribution": "UCI Online Retail, CC BY 4.0",
                "acquired_at": self.acquired_at,
                "input_path": self.input_path,
                "preprocessing": {
                    "required_columns": sorted(REQUIRED),
                    "drop_nonpositive_quantity": True,
                    "drop_negative_price": True,
                    "weights": self.weights,
                },
            },
            "items": self.items,
            "strategies": list(STRATEGIES),
            "recommendations": ranked,
        }
