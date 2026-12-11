# PLM-Change-Intelligence

## Purpose

E-CIA is a mini-PLM engineering-change intelligence prototype for exploring engineering change workflows and their impact. It is an independent project.

## Disclaimer

This project uses synthetic data only. It is independent and is not affiliated with or endorsed by any PLM vendor. It is a prototype, not a production decision system.

## Quickstart

Requires Python 3.12.

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation scripts, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate the environment.

### macOS/Linux

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Repository layout

```text
app/                    Application packages (API, database, PLM, graph, agents, RAG, validation, UI, schemas)
data/                   Synthetic documents, seed records, and change scenarios
docs/                   Project documentation and evidence
scripts/                Project scripts
tests/                  Unit, integration, and workflow tests
requirements.txt        Direct dependencies
requirements-lock.txt   Resolved dependency versions
```

## Status

Week 1 scaffold is in place. Application modules and tests have not been implemented yet; currently, `pytest -q` reports that no tests are present.