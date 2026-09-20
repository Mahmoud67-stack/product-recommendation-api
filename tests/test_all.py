from fastapi.testclient import TestClient
import json
from pathlib import Path

import pandas as pd
import pytest
from recommendation.engine import Recommender, normalize
from recommendation.api import create_app
from recommendation import cli

ROWS = [
    {
        "InvoiceNo": "1",
        "StockCode": "A",
        "Description": "red mug",
        "Quantity": 1,
        "InvoiceDate": "2010-12-01",
        "UnitPrice": 2,
        "CustomerID": "c1",
        "Country": "UK",
    },
    {
        "InvoiceNo": "1",
        "StockCode": "B",
        "Description": "red cup",
        "Quantity": 1,
        "InvoiceDate": "2010-12-01",
        "UnitPrice": 3,
        "CustomerID": "c1",
        "Country": "UK",
    },
    {
        "InvoiceNo": "2",
        "StockCode": "A",
        "Description": "red mug",
        "Quantity": 1,
        "InvoiceDate": "2010-12-02",
        "UnitPrice": 2,
        "CustomerID": "c2",
        "Country": "UK",
    },
    {
        "InvoiceNo": "2",
        "StockCode": "C",
        "Description": "blue plate",
        "Quantity": 1,
        "InvoiceDate": "2010-12-02",
        "UnitPrice": 4,
        "CustomerID": "c2",
        "Country": "UK",
    },
]


def test_signals_and_exclusion():
    e = Recommender(ROWS)
    assert e.recommend("A", "collaborative")[0]["item_id"] == "B"
    assert e.recommend("A", "content")[0]["item_id"] == "B"
    assert e.recommend("A", "popularity")[0]["item_id"] == "B"
    assert all(x["item_id"] != "A" for x in e.recommend("A"))


def test_hybrid_tie_is_stable():
    e = Recommender(ROWS, {"collaborative": 0, "content": 0, "popularity": 1})
    assert [x["item_id"] for x in e.recommend("A", "hybrid")] == ["B", "C"]


def test_customer_history_and_empty():
    e = Recommender(ROWS)
    with_history = e.collaborative_scores("A", "c1")
    without = e.collaborative_scores("A")
    assert with_history["B"] == without["B"] + 0.5
    assert e.collaborative_scores("A", "missing") == without


def test_exact_hybrid_weights():
    e = Recommender(ROWS, {"collaborative": 0.45, "content": 0.35, "popularity": 0.20})
    collab = e._scale(e.collaborative_scores("A"))
    content = e._scale(e.content_scores("A"))
    pop = e._scale(e.popularity_scores("A"))
    expected_b = 0.45 * collab.get("B", 0) + 0.35 * content.get("B", 0) + 0.20 * pop.get("B", 0)
    hybrid = {row["item_id"]: row["score"] for row in e.recommend("A", "hybrid")}
    assert hybrid["B"] == round(expected_b, 8)


def test_api_and_validation():
    client = TestClient(create_app(Recommender(ROWS)))
    assert client.get("/compare?item_id=A").status_code == 200
    assert {x["strategy"] for x in client.get("/compare?item_id=A").json()} == {
        "collaborative",
        "content",
        "hybrid",
        "popularity",
    }
    assert client.get("/recommend?item_id=A&strategy=nope").status_code == 400
    assert client.get("/recommend?item_id=missing").status_code == 404
    assert client.get("/recommend?item_id=A&limit=0").status_code == 422


def test_bad_schema():
    with pytest.raises(ValueError, match="missing columns"):
        normalize([{"StockCode": "A"}])


def test_cli_build_evaluate_and_download_metadata(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    frame = pd.DataFrame(ROWS)
    frame.to_excel("Online Retail.xlsx", index=False)
    monkeypatch.setattr(
        "sys.argv",
        ["cli", "build", "Online Retail.xlsx", "--output", "artifact.json"],
    )
    cli.main()
    artifact = json.loads(Path("artifact.json").read_text())
    assert "recommendations" in artifact
    assert artifact["metadata"]["input_path"] == "Online Retail.xlsx"
    assert "acquired_at" in artifact["metadata"]
    assert artifact["metadata"]["preprocessing"]["required_columns"]
    monkeypatch.setattr(
        "sys.argv",
        ["cli", "evaluate", "Online Retail.xlsx", "--output", "eval.json"],
    )
    cli.main()
    evaluation = json.loads(Path("eval.json").read_text())["evaluation"]
    assert evaluation["item_count"] == 3
    assert "nonempty_recommendations" in evaluation
    meta = {
        "source_url": cli.URL,
        "attribution": "UCI Online Retail, CC BY 4.0",
        "acquired_at": "2020-01-01T00:00:00+00:00",
        "filename": "Online Retail.xlsx",
    }
    assert meta["source_url"].endswith("online+retail.zip")
