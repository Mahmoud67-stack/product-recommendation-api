from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from .engine import STRATEGIES, Recommender


class Recommendation(BaseModel):
    item_id: str
    score: float


class Result(BaseModel):
    strategy: str
    item_id: str
    recommendations: list[Recommendation]


def create_app(engine: Recommender) -> FastAPI:
    app = FastAPI(title="Product Recommendation API", version="1.0.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/recommend", response_model=Result)
    def recommend(
        item_id: str = Query(min_length=1),
        strategy: str = "hybrid",
        limit: int = Query(10, ge=1, le=100),
        customer_id: str | None = None,
    ) -> Result:
        if strategy not in STRATEGIES:
            raise HTTPException(400, "unknown strategy")
        try:
            values = engine.recommend(item_id, strategy, limit, customer_id)
        except KeyError:
            raise HTTPException(404, "unknown item")
        recs = [Recommendation(item_id=v["item_id"], score=float(v["score"])) for v in values]
        return Result(strategy=strategy, item_id=item_id, recommendations=recs)

    @app.get("/compare", response_model=list[Result])
    def compare(
        item_id: str = Query(min_length=1),
        limit: int = Query(10, ge=1, le=100),
    ) -> list[Result]:
        try:
            results: list[Result] = []
            for strategy in STRATEGIES:
                values = engine.recommend(item_id, strategy, limit)
                recs = [Recommendation(item_id=v["item_id"], score=float(v["score"])) for v in values]
                results.append(Result(strategy=strategy, item_id=item_id, recommendations=recs))
            return results
        except KeyError:
            raise HTTPException(404, "unknown item")

    return app
