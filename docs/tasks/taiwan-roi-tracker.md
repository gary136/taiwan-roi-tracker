# Task: Taiwan Stock ROI Tracker

**Status**: In Progress
**Created**: 2026-04-19
**Branch**: main

---

## 1. Requirements

### Goal
Build a web dashboard that tracks 1-year and 5-year total return (price + dividends) for the top 300 Taiwan-listed stocks by market cap, with a TAIEX benchmark and outperformance filter.

### Success criteria
- Dashboard displays top 300 Taiwan stocks sorted by market cap with 1Y and 5Y ROI
- TAIEX benchmark (1Y and 5Y) shown as reference bar
- "Beat the Market" filter shows only stocks where `roi_5y > taiex_roi_5y OR roi_1y > taiex_roi_5y`
- ★ marker on cells that individually beat TAIEX 5Y ROI
- Search by stock code or name composes with the filter
- Data persists across redeploys (PostgreSQL in prod, SQLite in dev)
- Weekly/monthly refresh via manual trigger stores a new snapshot row

### Out of scope
- User authentication
- Real-time price streaming
- Historical trend charts (snapshots stored but chart UI not in scope)
- Non-Taiwan stocks

---

## 2. Current Behavior

No application exists. Starting from scratch in `/Users/gary/Web-Applications/taiwan-roi-tracker/`.

---

## 3. Proposed Solution

Python Flask backend fetches TWSE market cap data + yfinance historical prices/dividends, computes ROI, and stores snapshots in SQLAlchemy-managed DB. React/TypeScript frontend renders a sortable, filterable dashboard.

### Proposed flow

```
User opens dashboard
        │
        ▼
┌─────────────────────────┐
│ React frontend (port 3000)│
│ GET /api/data            │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────────────────────┐
│ Flask backend (port 5001)               │
│ Query latest snapshot from DB           │
│ If empty → trigger background fetch     │
└────────────┬────────────────────────────┘
             │
       ┌─────┴──────┐
       ▼            ▼
┌────────────┐  ┌────────────────────────────┐
│ TWSE API   │  │ yfinance                   │
│ top 300    │  │ ^TWII benchmark (5yr)       │
│ by mkt cap │  │ 300 stock tickers (5yr)     │
└─────┬──────┘  └────────────┬───────────────┘
      └──────────────────────┘
                 │
                 ▼
┌─────────────────────────────┐
│ Compute ROI for each stock  │
│ Insert snapshot to DB       │
└─────────────────────────────┘
```

### Key decisions
- SQLAlchemy abstraction: SQLite locally, PostgreSQL in production via `DATABASE_URL`
- yfinance batch download with `threads=True` for performance
- TAIEX is price-return only (index, no dividend adjustment)
- Filter condition: `roi_5y > taiex_roi_5y OR roi_1y > taiex_roi_5y` (both vs market 5Y)

---

## 4. Implementation Phases

### Phase 1 — Project scaffold + skills
**Goal**: Create the folder structure, copy/adapt skill files and config from roommate-finder.
**Files to change**:
- `.claude/commands/workflow/*.md` — copied/adapted from roommate-finder
- `.claude/commands/quality/review.md` — copied/adapted
- `frontend/tailwind.config.js`, `postcss.config.js`, `tsconfig.json` — copied
- `frontend/src/components/common/ErrorBoundary.tsx` — copied
- `frontend/src/components/common/Header.tsx` — stripped of auth/nav
- `frontend/src/utils/apiHelpers.ts` — auth functions removed

**Estimated lines changed**: ~300 (all new files, no production logic)
**Test criteria**: All files exist at correct paths; TypeScript in copied files has no errors relevant to this project.

### Phase 2 — Flask backend + DB models
**Goal**: Implement Flask API with SQLAlchemy models and all three routes returning correct response shapes.
**Files to change**:
- `backend/app.py` — Flask app, SQLAlchemy models, routes
- `backend/requirements.txt`
- `backend/.env.example`

**Estimated lines changed**: ~200
**Test criteria**: `python app.py` starts without error; `GET /api/status` returns JSON; DB tables created automatically.

### Phase 3 — Data fetch logic (TWSE + yfinance)
**Goal**: Implement background fetch job that populates the DB with TWSE top-300 + yfinance ROI data.
**Files to change**:
- `backend/app.py` — add `fetch_and_store()` function

**Estimated lines changed**: ~180
**Test criteria**: Triggering `GET /api/refresh` inserts a snapshot; `GET /api/data` returns stock list with numeric ROI values for TSMC (2330).

### Phase 4 — React frontend shell + dashboard component
**Goal**: Build the React app with the dashboard table, benchmark bar, search, and Beat-the-Market filter.
**Files to change**:
- `frontend/package.json`
- `frontend/src/index.tsx`
- `frontend/src/App.tsx`
- `frontend/src/components/StockTable.tsx`
- `frontend/src/hooks/useStockData.ts`

**Estimated lines changed**: ~350
**Test criteria**: `npm start` renders the dashboard; table shows data from backend; filter toggles correctly; ★ markers appear on outperforming cells.

### Phase 5 — Polish + deployment config
**Goal**: Add loading/error states, CORS config, and production deployment files.
**Files to change**:
- `backend/app.py` — CORS headers, `Procfile`
- `frontend/src/components/common/Header.tsx` — final styling
- `railway.toml` or `render.yaml`

**Estimated lines changed**: ~80
**Test criteria**: `CI=true npm run build` succeeds; backend responds correctly when `DATABASE_URL` is set.

---

## 5. Review Notes
*(review agent fills this section)*

**Decision**: [ ] Approved  [ ] Approved with changes  [ ] Needs rework

---

## 6. Implementation Log

### Phase 1 — Project scaffold + skills
**Status**: [ ] Pending  [ ] In Progress  [x] Complete
**Commit**: `089737b`
**Files changed**:
- `.claude/commands/workflow/plan.md` (copied)
- `.claude/commands/workflow/task-doc.md` (copied)
- `.claude/commands/workflow/implement.md` (adapted)
- `.claude/commands/workflow/implement-review.md` (new)
- `.claude/commands/workflow/validate.md` (adapted)
- `.claude/commands/workflow/debug.md` (adapted)
- `.claude/commands/quality/review.md` (adapted)
- `docs/tasks/taiwan-roi-tracker.md` (new)
- `frontend/tailwind.config.js` (copied)
- `frontend/postcss.config.js` (copied)
- `frontend/tsconfig.json` (copied)
- `frontend/src/components/common/ErrorBoundary.tsx` (copied)
- `frontend/src/components/common/Header.tsx` (adapted)
- `frontend/src/utils/apiHelpers.ts` (adapted)

**Success criteria**:
- ✅ All files exist at correct paths
- ✅ No project-specific roommate-finder logic in copied files
- ✅ Skill files reference correct test commands (pytest / npm) for this stack

---

### Phase 2 — Flask backend + DB models
**Status**: [ ] Pending  [ ] In Progress  [x] Complete
**Commit**: `0d72f41`
**Files changed**:
- `backend/app.py` — Flask app, SQLAlchemy models, routes
- `backend/requirements.txt`
- `backend/.env.example`

**Success criteria**:
- ✅ `python app.py` starts without error; DB tables auto-created
- ✅ `GET /api/status` returns `{"has_data": false, "captured_at": null, "stock_count": 0}`
- ✅ `POST /api/refresh` returns `{"status": "started"}`

---

### Phase 3 — Data fetch logic
**Status**: [ ] Pending  [ ] In Progress  [x] Complete
**Commit**: `13ed5af`
**Files changed**:
- `backend/app.py` — `fetch_and_store()`, `_fetch_goodinfo_top300()`, `_stock_roi()`, `_compute_roi()`

**Success criteria**:
- ✅ GoodInfo returns 300 stocks; TSMC rank=1 code=2330
- ✅ TSMC 1Y ROI ~137%, 5Y ROI ~277% (plausible)
- ✅ TAIEX 1Y ~100%, 5Y ~115% (plausible)
- ✅ Timezone fix: uses stock price index's own timezone per ticker

---

### Phase 4 — React frontend
**Status**: [ ] Pending  [ ] In Progress  [x] Complete
**Commit**: `09c0314`
**Files changed**:
- `frontend/package.json`, `frontend/public/index.html`
- `frontend/src/index.tsx`, `frontend/src/index.css`
- `frontend/src/App.tsx`
- `frontend/src/hooks/useStockData.ts`
- `frontend/src/components/BenchmarkBar.tsx`
- `frontend/src/components/StockTable.tsx`
- `.gitignore`

**Success criteria**:
- ✅ `CI=true npm run build` succeeds (Node 24, ajv@8 fix applied)
- ✅ Beat-the-Market filter: `roi_5y > taiex_5y OR roi_1y > taiex_5y`
- ✅ ★ markers on outperforming cells; sort by rank/roi/market_cap; search composable

---

## 7. Final Verification
*(after all phases)*

- [ ] All phases complete
- [ ] `CI=true npm run build` passes (frontend)
- [ ] `python app.py` starts without error
- [ ] TSMC (2330) shows plausible ROI values
- [ ] Beat-the-Market filter works correctly
- [ ] Deployment config present
