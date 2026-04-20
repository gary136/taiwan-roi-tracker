Run a complete validation of the current implementation against its success criteria.

---

## 1. Automated Tests

```bash
# Frontend
CI=true npm test -- --watchAll=false

# Specific file
CI=true npm test -- [file] --watchAll=false

# Backend — start server and hit endpoints
cd backend && python app.py &
curl -s http://localhost:5001/api/status | python3 -m json.tool
curl -s http://localhost:5001/api/data | python3 -m json.tool | head -40
```

Report results as: `N/N passing`, list any failures with their error messages.

## 2. Build Verification

```bash
# Frontend
CI=true npm run build

# Backend
cd backend && python app.py  # verify no startup errors
```

Must complete with zero errors. ESLint warnings are errors in CI.

## 3. TypeScript Check
Build output confirms no type errors. Flag any `any` types added without justification.

## 4. Success Criteria Verification

For each criterion defined before implementation, verify:

```
## Verification Results

### Functional Requirements
- ✅/❌ [Criterion]: [how verified] — [result]

### Technical Requirements
- ✅/❌ Frontend build: [success/failure]
- ✅/❌ Backend startup: [success/failure]
- ✅/❌ TypeScript: [clean/errors]

### Acceptance Conditions
- ✅/❌ [Condition]: [evidence]

**Overall**: ✅ Ready to proceed / ❌ Issues found
```

## 5. Code Quality Check

### Frontend checks
- [ ] No API calls directly in components — all fetching in hooks (`useStockData`)
- [ ] `useEffect` deps are primitives, not objects/arrays
- [ ] Loading and error states shown in UI
- [ ] No `any` types in TypeScript without justification
- [ ] No hardcoded URLs (use `getApiBaseUrl()`)

### Backend checks
- [ ] Every Flask route has try/except
- [ ] Response shape is always `{ success, message, data? }`
- [ ] No secrets or hardcoded values — use env vars
- [ ] `DATABASE_URL` env var controls DB connection
- [ ] No `print()` left in production paths (use `app.logger`)

### General
- [ ] No `console.log` in production frontend paths
- [ ] No committed `.env` files

## 6. Live API Smoke Test

```bash
# Start backend
cd backend && python app.py &

# Check status
curl -s http://localhost:5001/api/status

# Trigger refresh (takes 2-3 min for full fetch)
curl -s -X POST http://localhost:5001/api/refresh

# Check data after refresh
curl -s http://localhost:5001/api/data | python3 -c "
import sys, json
d = json.load(sys.stdin)
print('Benchmark:', d['benchmark'])
print('Stock count:', len(d['stocks']))
tsmc = next((s for s in d['stocks'] if s['code'] == '2330'), None)
print('TSMC:', tsmc)
"
```

## 7. Manual Testing Steps

1. Start backend: `cd backend && python app.py`
2. Start frontend: `cd frontend && npm start`
3. Open `http://localhost:3000`
4. **Verify**: TAIEX benchmark bar shows 1Y and 5Y values
5. **Verify**: Table shows stocks with ROI values (not all N/A)
6. **Verify**: Clicking "Beat the Market" filters the list
7. **Verify**: ★ appears on cells that beat TAIEX 5Y ROI
8. **Verify**: Search by "2330" shows only TSMC
9. **Verify**: Clicking "Refresh" shows loading state, then updates data
10. **Verify**: Sorting by 1Y ROI column reorders the table
