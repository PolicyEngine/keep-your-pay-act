# Keep Your Pay Act Calculator

Interactive calculator for estimating the impact of Senator Cory Booker's Keep Your Pay Act.

**Live site:** https://policyengine.org/us/keep-your-pay-act

## Structure

- **frontend/** — Next.js 16 dashboard (Tailwind, React Query, Recharts)
- **backend/** — FastAPI household calculator
- **kypa_calc/** — Core Python calculation logic (microsimulation, household, reform)
- **scripts/** — Data pipeline for precomputed CSV/JSON results

## Getting started

### Frontend

```bash
cd frontend
npm install

npm run dev    # runs on http://localhost:3008
```

### Backend

Start in the repository root. Generate the aggregate data before starting the API.

```bash
python scripts/precompute.py
cd backend
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### National impact data

The dashboard reads the published CSVs in `frontend/public/data/` directly.
During backend setup or deployment, run `python scripts/precompute.py` from the
repository root to build `backend/data/aggregate.json` from those CSVs. Leave
the generated JSON out of Git. Run `python scripts/pipeline.py` only to refresh
the national CSVs, then regenerate the JSON.

`GET /api/aggregate?year=2035` returns the 2035 results. The endpoint accepts
one year from 2026 through 2035 and defaults to 2026.

## Status

Reform parameters wired up (PE policy ID 96180). National estimates cover 2026–2035.
