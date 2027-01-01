import json
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data"


@router.get("/aggregate")
async def aggregate(year: Annotated[int, Query(ge=2026, le=2035)] = 2026):
    path = DATA_DIR / "aggregate.json"
    try:
        with path.open() as source:
            return json.load(source)[str(year)]
    except (FileNotFoundError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Aggregate data unavailable for {year}. Run python scripts/precompute.py",
        ) from exc
