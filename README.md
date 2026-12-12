# PLM-Change-Intelligence

E-CIA is a mini-PLM engineering-change intelligence prototype for exploring engineering-change workflows and impact analysis.

## Disclaimer

This independent prototype uses synthetic data only. It is not affiliated with or endorsed by any PLM vendor, and it is not a production decision system.

## Quickstart

Requires Python 3.12 or newer.

### Windows (PowerShell)

```powershell
git clone https://github.com/adityakailaje/PLM-Change-Intelligence.git
Set-Location PLM-Change-Intelligence
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m app.database.seed
uvicorn app.api.main:app --reload
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for the interactive API. In a second terminal, run:

```powershell
python -m pytest -q
ruff check .
```

If PowerShell blocks activation scripts, use `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or invoke `.venv\Scripts\python.exe` and `.venv\Scripts\ruff.exe` directly.

### macOS/Linux

```sh
git clone https://github.com/adityakailaje/PLM-Change-Intelligence.git
cd PLM-Change-Intelligence
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m app.database.seed
uvicorn app.api.main:app --reload
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). In a second terminal, run `python -m pytest -q` and `ruff check .`.

### Seed behavior

`python -m app.database.seed` validates checked-in CSVs, drops and recreates the SQLite schema, and loads the reproducible clean seed. The database is at `data/ecia.db` and is intentionally ignored by Git; the CSV files are the source of truth. **Seeding is destructive to the local database.**

Use `python -m app.database.seed --with-defects` only when testing the isolated validation fixture. It rebuilds the database and adds deliberately invalid records. Run the normal seed command again to restore the clean database.

For isolated databases, pass `--database-path path-to-your-sqlite-file` to `python -m app.database.init_db` and `python -m app.database.seed`; the seed command also accepts `--with-defects`. Alternatively, set `ECIA_DB_PATH` before running the commands to change the default database location.

### Deterministic impact analysis

Run an impact report for a documented ECR scenario against the clean synthetic seed, or generate the raw scorecard for all frozen expected-impact labels:

```powershell
python -m scripts.run_scenario ECR-024
python -m scripts.score_impacts
python -m scripts.score_impacts --label-version corrected --output docs/evidence/week2/impact_scorecard_final.md
python -m scripts.score_validation
```

Impact policy is loaded from `data/config/impact_policy.yaml`. The application engine does not read expected-impact labels; only the scoring script reads `data/change_scenarios/expected_impacts/`.

## API

- `GET /health`
- `GET /items/{item_id}`
- `GET /items/{item_id}/revisions`
- `GET /items/{item_id}/bom?levels=1|all&as_of=YYYY-MM-DD`
- `GET /items/{item_id}/where-used?levels=1|all&as_of=YYYY-MM-DD`
- `GET /validation/static-report?as_of=YYYY-MM-DD`
- `GET /items/{item_id}/documents?as_of=YYYY-MM-DD`

When omitted, `as_of` defaults to the current date. Provide a fixed date for reproducible historical queries. Unknown records return a structured 404; a detected BOM cycle returns 409 and includes its cycle path. The mock adapter is read-only; change-record writes are not implemented.

## Repository layout

```text
app/                    API, database, PLM, graph, agent, RAG, UI and schema packages
data/                   Synthetic seed records and change scenarios
docs/                   Decisions, architecture, process and evaluation documentation
scripts/                Reproducible project maintenance scripts
tests/                  Unit and integration tests
requirements.txt        Direct dependencies
requirements-lock.txt   Resolved dependency versions
```

## Status

Week 2 adds deterministic PLM graph traversal, impact analysis, static validation, scoped readiness, and reproducible evaluation scorecards. The synthetic expected-impact labels and defect manifest are evaluation ground truth; documented corrections are tracked in `docs/label_errata.md`. See `docs/week2_results.md` for metrics, error analysis, and known limitations. Week 3 environment checks are documented separately; Week 3 application features have not started.
