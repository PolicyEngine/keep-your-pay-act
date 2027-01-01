import csv
import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.routes import aggregate
from scripts import precompute

DATA = Path(__file__).resolve().parents[1] / "frontend/public/data"
YEARS = [str(year) for year in range(2026, 2036)]


def rows(name, year):
    with (DATA / name).open(newline="") as source:
        return [row for row in csv.DictReader(source) if row["year"] == year]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(aggregate, "DATA_DIR", tmp_path)
    app = FastAPI()
    app.include_router(aggregate.router, prefix="/api")
    return TestClient(app)


def test_published_aggregates(tmp_path, monkeypatch):
    output = tmp_path / "data/aggregate.json"
    monkeypatch.setattr(precompute, "OUTPUT", output, raising=False)
    precompute.main()
    data = json.loads(output.read_text())
    assert sorted(data) == YEARS
    total = 0
    for year, result in data.items():
        metrics = {r["metric"]: float(r["value"]) for r in rows("metrics.csv", year)}
        total += metrics["budgetary_impact"]
        assert len(result["budget"]) == 5
        for name, value in metrics.items():
            assert result["budget"].get(name, result.get(name)) == value
        for level in ("poverty", "deep_poverty"):
            for group in ("all", "child"):
                prefix = level
                if group == "child":
                    prefix = level.replace("poverty", "child_poverty")
                assert result["poverty"][level][group] == {
                    scenario: metrics[f"{prefix}_{scenario}_rate"]
                    for scenario in ("baseline", "reform")
                }

        dist = rows("distributional_impact.csv", year)
        assert len(dist) == 10
        for kind in ("average", "relative"):
            assert result["decile"][kind] == {
                r["decile"]: float(r[f"{kind}_change"]) for r in dist
            }

        winners = rows("winners_losers.csv", year)
        assert len(winners) == 11
        by_decile = {r["decile"]: r for r in winners}
        for field in ("gain_more", "gain_less", "no_change", "lose_less", "lose_more"):
            key = field if field == "no_change" else field + "_than_5pct"
            column = key.replace("_than", "")
            intra = result["intra_decile"]
            assert intra["all"][key] == float(by_decile["All"][column])
            assert intra["deciles"][key] == [
                float(by_decile[str(i)][column]) for i in range(1, 11)
            ]

        brackets = rows("income_brackets.csv", year)
        assert len(brackets) == 7
        assert result["by_income_bracket"] == [
            {
                "bracket": r["bracket"],
                "beneficiaries": float(r["beneficiaries"]),
                "total_cost": float(r["total_cost"]),
                "avg_benefit": float(r["avg_benefit"]),
            }
            for r in brackets
        ]
    assert total == pytest.approx(-6_393_413_575_840.9700, abs=0.01, rel=0)


def test_year_selection(client, tmp_path):
    amounts = {"2026": -538_930_802_889.3920, "2035": -728_003_007_584.4250}
    data = {year: {"budget": {"budgetary_impact": n}} for year, n in amounts.items()}
    (tmp_path / "aggregate.json").write_text(json.dumps(data))
    for year, expected in data.items():
        response = client.get("/api/aggregate", params={"year": year})
        assert response.status_code == 200
        assert response.json() == expected
    assert client.get("/api/aggregate").json() == data["2026"]


@pytest.mark.parametrize("year", [2025, 2036])
def test_unsupported_year(client, year):
    assert client.get("/api/aggregate", params={"year": year}).status_code == 422


def test_missing_data(client):
    response = client.get("/api/aggregate")
    assert response.status_code == 503
    assert "python scripts/precompute.py" in response.json()["detail"]


def test_missing_year(tmp_path, monkeypatch):
    output = tmp_path / "aggregate.json"
    monkeypatch.setattr(precompute, "OUTPUT", output, raising=False)
    monkeypatch.setattr(precompute, "DATA", tmp_path, raising=False)
    for name in (
        "metrics.csv",
        "distributional_impact.csv",
        "income_brackets.csv",
        "winners_losers.csv",
    ):
        lines = (DATA / name).read_text().splitlines(keepends=True)
        if name == "winners_losers.csv":
            lines = [line for line in lines if not line.startswith("2031,")]
        (tmp_path / name).write_text("".join(lines))
    with pytest.raises(ValueError, match="2031"):
        precompute.main()
    assert not output.exists()


def test_published_responses(client, tmp_path, monkeypatch):
    monkeypatch.setattr(
        precompute, "OUTPUT", tmp_path / "aggregate.json", raising=False
    )
    precompute.main()
    for year, amount in [(2026, -538_930_802_889.3920), (2035, -728_003_007_584.4250)]:
        response = client.get("/api/aggregate", params={"year": year})
        assert response.status_code == 200
        assert response.json()["budget"]["budgetary_impact"] == pytest.approx(
            amount, abs=0.01, rel=0
        )
