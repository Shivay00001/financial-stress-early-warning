# Financial Stress Early Warning Tool

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Monthly cash, burn, receivables, payables, EMIs and revenue trend in — runway, debt-service cover, current ratio and a red/amber/green stress score out.

> No secrets, no external requests, no paid service. Stdlib-only Python server for local runs; the page itself computes everything in the browser, so it also works as a static page.

## Quick start

```bash
python3 app.py            # serves on http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Open http://localhost:8000, fill in your numbers, and calculate. Or open `index.html` directly from any static host — all compute runs in client-side JavaScript, inputs persist in `localStorage`, and CSV/JSON export downloads locally. Nothing you enter is sent anywhere.

## Inputs

| Field | Format | Notes |
|---|---|---|
| `cash_in_bank`, `monthly_burn`, `monthly_revenue`, `monthly_operating_expenses`, `monthly_emi` | numbers (Rs.) | All required, ≥ 0 |
| `revenue_trend_pct` | number | Last 3 months vs prior 3, or your estimate; −100 to 1000 |
| `receivables`, `payables`, `current_assets`, `current_liabilities`, `total_debt` | numbers (Rs.) | All required, ≥ 0 |

## Outputs

Runway months (cash ÷ burn; "no burn" when burn is 0); debt-service coverage ratio (net operating income ÷ EMI; "no EMI" when EMI is 0); current ratio; monthly net operating income; stress score 0–100 with Green (0–29) / Amber (30–59) / Red (60–100); the 3 earliest warning signals in plain language.

## Rules used

- Runway under 3 months adds 30 points, under 6 adds 20, under 12 adds 10. DSCR under 1.0 adds 25, under 1.25 adds 15. Current ratio under 1.0 adds 20, under 1.5 adds 10. Falling revenue adds 15, flat revenue adds 5. Receivables over 1.5× payables adds 10. Total debt over a full year of revenue adds 10. Score capped at 100.
- Every threshold is a rule of thumb, labelled as such. This is an early-warning aid, not advice.

## Design generations

Applied the Main Researcher System method (Divergence → Convergence → Validation; Sourced track where tests exist, Heilmeier gate where no benchmark exists). Three generations, no gut-feel picks:

- **Generation 1 — runway only (Design Thinking prototype).** Cash ÷ burn. Sourced-track verdict: a single number misses debt and liquidity stress entirely — failed the Stage-Gate.
- **Generation 2 — three ratios (TRIZ: resolve the single-metric contradiction by combining independent signals).** Added DSCR and current ratio plus revenue trend, receivables/payables and debt load. Sourced-track verdict: 30 sim checks cover healthy, amber and critical cases and the no-burn / no-EMI / no-liabilities edges.
- **Generation 3 — score + signals + standalone (Stage-Gate + production-readiness audit).** 0–100 score with bands, top-3 plain-language warning signals ordered by severity, client-side JS mirror, localStorage, CSV/JSON export, security headers, escaping. Heilmeier gate: the tool answers "what is new" honestly — nothing; it only combines numbers the user already has, and says so.

## Architecture

```mermaid
flowchart LR
    subgraph Browser["Browser (static page)"]
        UI["index.html form + gauge"]
        JS["Client JS scoring"]
        LS["localStorage inputs"]
    end
    subgraph Local["Local run (optional)"]
        PY["app.py stdlib server"]
        EN["stress_engine.py"]
        ST["storage.py → data/items.json"]
    end
    UI --> JS
    JS --> LS
    UI -. "POST /api/calc (local only)" .-> PY
    PY --> EN
    PY --> ST
```

## Production-readiness snapshot

| Domain | Status | Evidence |
|---|---|---|
| Functionality | PASS | sim + live tests (see below); client JS verified against the engine in Node |
| Security | PASS | No secrets; no external deps/CDN; all user-rendered output escaped; security headers on every response (`_headers` for the static deploy too); 1 MB body cap; row caps |
| Validation | PASS | Strict input validation in engine and client; bad input returns 400, never a crash |
| Data integrity | PASS | Pure functions over user inputs; saved results capped at 100, newest last |
| Testing | PASS | `test_sim.py` (real maths) + `test_live.py` (real HTTP) + Node client-JS harness |
| Deployment | PASS | Static `index.html` deploys to Cloudflare Pages; `app.py` is the optional local server |
| Cost | PASS | ₹0 — stdlib only, no paid service |

## Files

- `app.py` — stdlib-only HTTP server (`GET /`, `/api/status`, `/api/items`, `/api/item/<id>`, `/api/export/<id>`, `POST /api/calc`, `/api/save`, `/api/delete`)
- `stress_engine.py` — pure logic: `parse_inputs`, `build`, `export_text`
- `index.html` — fully functional standalone page (client-side compute, localStorage, CSV/JSON export)
- `storage.py` — local JSON storage under `data/`
- `test_sim.py`, `test_live.py` — tests (see below)
- `brain.md` — project memory (requirements, architecture, decisions)

## Tests

```bash
python3 test_sim.py   # engine maths, no server
python3 test_live.py  # boots app.py, exercises the real HTTP endpoints
node /tmp/verify_client.js  # client-side JS vs engine (batch harness, run from the batch root)
```

All figures come only from the numbers you enter. Scores and thresholds are labelled as aids / rules of thumb, never as ratings or advice.