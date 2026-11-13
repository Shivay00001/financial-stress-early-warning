# brain.md — Financial Stress Early Warning Tool

## Project requirements
Monthly cash, burn, revenue, expenses, EMI, revenue trend, receivables, payables, current assets/liabilities, total debt in; runway, DSCR, current ratio, 0-100 stress score (Green/Amber/Red) + top-3 plain-language warning signals out.

## Current architecture
- `app.py` — stdlib-only HTTP server (same pattern as the other free-ai-apps).
- Engine module — pure logic (`parse_inputs`, `build`, `export_text`); no I/O, no secrets, no external deps.
- `index.html` — fully functional standalone page: all compute in client-side JS (mirror of the engine), localStorage persistence, CSV/JSON export, no CDN.
- `storage.py` + `data/items.json` — local saved results, capped at 100.
- `test_sim.py` (engine maths) + `test_live.py` (real HTTP) + Node client-JS harness.
stress_engine.py: runway = cash/burn (None when burn is 0); DSCR = NOI/EMI (None when EMI is 0); current ratio (None when CL is 0); additive point rules, capped at 100.

## Current state / progress
- Built, sim-tested, live-tested, client-JS verified. Private GitHub repo + Cloudflare Pages deploy: see final batch report (coordinator's tracker).
- No-burn / no-EMI / no-current-liabilities edges return None, not a division error.

## Important decisions
- All thresholds are labelled rules of thumb; bands Green 0-29, Amber 30-59, Red 60-100.
- Security: all user-rendered output escaped; security headers on every response; 1 MB body cap; row caps on all lists; no secrets anywhere.
- Scores/thresholds are labelled as aids / rules of thumb, never as ratings or advice.
- Never break existing code: engine changes are verified by re-running test_sim.py + test_live.py in the same run.
