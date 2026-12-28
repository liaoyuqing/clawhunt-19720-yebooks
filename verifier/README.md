# Yebooks verifier (independent black-box acceptance suite)

Author: the verifier was written from the task contract and the three requirement rounds,
independently from the reference implementation. It observes only public HTTP endpoints
and the rendered pages; it never imports application modules or reads database tables.

## Layout

| Path | Purpose |
| --- | --- |
| `fixtures/dataset.py` | Hidden seeds: `hidden` (3 books 101-103, 6 printings 201-206 with a deliberate duplicate printing number, 18 errata 301-318) and `volume` (1,000 errata 1001-2000 on book 201 / printing 401). |
| `fixtures/make_dataset.py` | CLI that writes a seed to JSON for `python -m app.seed_cli --data`. |
| `tests/` | pytest black-box API suite: `test_r1_errata.py`, `test_r2_reprints.py`, `test_r3_concurrency.py`, `test_volume.py`. Each test boots a fresh uvicorn process on a fresh seeded database. |
| `ui/` | Playwright UI suite: `legacy.spec.ts`, `errata.spec.ts`, `workflow.spec.ts`, `volume.spec.ts` (`@volume` tagged). |
| `serve.mjs` | Static server for the built frontend with SPA fallback and `/api` reverse proxy. |
| `run.py` | One-command runner (pytest, UI default seed, UI volume seed). |

## Requirements

- Python 3.12 with the app backend virtualenv (the verifier needs `pytest` 8.3.4 and `httpx` 0.28.1, both in the app `requirements-dev.txt`).
- Node 22 LTS and the app frontend dependencies (built with `npm run build`).
- Verifier dev dependency `@playwright/test` 1.66.1 and its Chromium browser (`npx playwright install chromium` if not cached).

## Run

```bash
# from the repository root; install the verifier dependency and browser once
cd verifier && npm install && npx playwright install chromium && cd ..
# then point run.py at an installed + built copy of the app
python verifier/run.py --app workspace/yebooks
```

`run.py` creates the backend venv when missing, runs `npm ci` and `npm run build` for the frontend, and installs the verifier npm dependency if needed; pass `--skip-install` to make it fail fast when something is missing. Backend dependencies are installed into the app venv from `requirements-dev.txt` (pytest 8.3.4, httpx 0.28.1) when absent.

`run.py` prints the real exit codes: `VERIFIER api exit=0 ui exit=0 volume exit=0` means all three suites passed.
Use `--skip-install`, `--no-build`, `--skip-api` or `--skip-ui` for narrower reruns. The backend Python is
detected at `<app>/backend/.venv/Scripts/python.exe` (Windows) or `<app>/backend/.venv/bin/python`;
override with `VERIFY_BACKEND_PYTHON`.

## What is asserted

- R1: errata create/list/filter/paginate, pending→accepted/rejected transitions, mandatory rejection reason, reason preserved.
- R2: reprint detail stats (`appliedInPrevious`, `appliedInDraft`, `pending`, `rejected`), baseline copy from the latest
  printing, candidates = accepted and not yet applied, single-draft ownership of an erratum, immutable history including rejection reasons.
- R3: mandatory `Idempotency-Key` (same key + same body replays the stored result, same key + different body is 409, persistence
  across a server restart), draft `version` conflict responses with `currentVersion`, concurrent apply of the same erratum yields
  exactly one 200 and one 409, concurrent double lock yields exactly one 200 and one 409, locking re-checks duplicate printing
  numbers, a locked printing rejects further writes, roles enforced on the API (401/403), and the legacy `/api/books`,
  `/api/printings`, `/api/categories` and CSV export stay backward compatible.
- Volume: 1,000 errata paginate without gaps or duplicates, counts stay exact, and the UI issues one list request per page
  (no per-row follow-up calls, no duplicated initial fetch).

## Notes

- Timings are never asserted; only data and UI state.
- Each API test gets its own port, temp database and uvicorn process, so tests do not share mutable state.
- UI tests use the shipped demo seed for the default run (accounts `editor1`, `editor2`, `chief`, `printops`, password `yebooks-demo`).
- The verifier intentionally treats hidden seeds, cross-month dates and shuffled request order as normal input to catch hardcoding.

