Follow this debugging workflow for the issue described above.

Do not guess or jump to fixes. Diagnose first.

---

## Step 1 — Reproduce & Define the Problem
- State the exact symptom (error message, wrong behavior, expected vs actual)
- Identify when it occurs (which endpoint, which component, which data)
- Confirm it's reproducible or note the pattern if intermittent

## Step 2 — Trace the Code Path

For **frontend bugs**:
- Which component renders the wrong output?
- Which hook provides the data? (`useStockData`) What does it return?
- Which fetch call is made? What does the response look like?
- Are there `useEffect` dependency issues causing stale data or loops?

For **backend bugs**:
- Which Flask route is called?
- What does the request contain? (log `request.args` / `request.json`)
- Which SQLAlchemy query runs? Does it return what's expected?
- Is the background thread completing without error? (check thread logs)

For **data fetch bugs** (TWSE / yfinance):
- Is the TWSE API returning expected JSON? (test with `curl` directly)
- Is yfinance returning data for the ticker? (test in Python REPL: `yf.Ticker("2330.TW").history(period="5y")`)
- Are dividends being found in the correct date range?
- Is the ticker format correct? (`.TW` suffix required)

## Step 3 — Form a Hypothesis
State the suspected root cause as a specific, falsifiable claim:
> "The bug is caused by X in Y file at line ~Z because..."

## Step 4 — Verify the Hypothesis
Read the suspected code. Check:
- Is the hypothesis consistent with the symptom?
- Are there other explanations?
- What evidence confirms or refutes it?

Do NOT apply a fix until the root cause is confirmed.

## Step 5 — Fix
- Make the minimal change that addresses the root cause
- Do not refactor surrounding code unless directly related
- Follow existing patterns

## Step 6 — Verify the Fix
```bash
# Backend
cd backend && python app.py
curl -s http://localhost:5001/api/status

# Frontend
CI=true npm run build
```
Confirm the original symptom no longer occurs and no regressions introduced.

---

## Common Bug Patterns

| Symptom | Likely Cause |
|---------|-------------|
| yfinance returns empty DataFrame | Ticker missing `.TW` suffix, or stock was recently delisted |
| ROI shows N/A for all stocks | Date range mismatch — check `history(period="5y")` returns enough rows |
| TWSE API returns 404 or empty | Endpoint changed — verify `t187ap03_L` at openapi.twse.com.tw |
| DB not persisting between restarts | Using SQLite on ephemeral filesystem (production) — set `DATABASE_URL` to PostgreSQL |
| Background thread silently fails | Exception swallowed — add `app.logger.exception()` in thread's except block |
| Frontend shows stale data | `useEffect` dep missing — ensure `refetch` trigger is in deps array |
| CORS error in browser | Flask-CORS not configured for `http://localhost:3000` |
| `dividend` values are 0 | yfinance `.dividends` returns empty Series — check ticker and date range |
