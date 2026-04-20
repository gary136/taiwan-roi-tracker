Implement **one phase at a time**. Complete the full cycle — including commit — before moving to the next phase.

---

## Cycle per Phase: Implement → Test → Simulate Review → Commit

### 1. Before Coding — Define Success Criteria

State these BEFORE writing any code:

```
## Phase [N] Success Criteria
### Functional Requirements
- [ ] [what must work]
### Technical Requirements
- [ ] Frontend: CI=true npm run build succeeds / no TypeScript errors
- [ ] Backend: python app.py starts without error
### Acceptance Conditions
- [ ] [measurable condition]
```

### 2. Implement & Test

**Code changes**:
- Make the minimal changes needed for this phase only
- Follow existing patterns (hooks → fetch in `useStockData`, Flask routes → fetch logic)
- Add comments only where logic is non-obvious

**Tests**:
```bash
# Frontend
CI=true npm test -- [file] --watchAll=false

# Backend — run Flask and hit endpoints with curl
cd backend && python app.py &
curl http://localhost:5001/api/status
```

**Build**:
```bash
# Frontend
CI=true npm run build

# Backend
cd backend && python app.py   # verify no startup errors, Ctrl-C after
```

Verify all success criteria are met. Fix failures before proceeding.

### 3. Simulate User Review

**Act as the user doing a review.** You are no longer the implementer — you are the user checking the work.

**Review the code**:
- Does it follow project conventions (CLAUDE.md)?
- Are all success criteria from step 1 met?
- Any logic errors, missing error handling, or security issues?
- Does it integrate cleanly with existing code?

**Simulate manual testing** — trace each step through the code as a user would experience it:
```
Manual test steps:
1. [User action] → trace which function/route handles this
2. [Expected result] → trace what the code would actually return/render
3. Determine: would the user see the expected result? Yes / No
```
If any step would produce the wrong result, fix the code and re-simulate before proceeding.

**Verify each success criterion** — mark ✅ Pass or ❌ Fail. Do NOT proceed if any fail.

### 4. Present Results

Show what was done:
- What was changed and why
- Test/build status
- Success criteria verification (✅/❌ each one)
- Manual test simulation results

**Manual verification checklist** — list anything that cannot be confirmed by code tracing:
- Visual rendering / layout
- Real data load from TWSE + yfinance
- Filter and search interactions
- Refresh button triggering a new snapshot

Format as a numbered checklist. If nothing requires manual verification, write "No manual verification needed for this phase."

### 5. Commit
```
[type](scope): brief description

- Change 1
- Change 2
- Files: file1.py, file2.tsx
```

### 6. Log — update § 6 of the task doc for this phase

After committing, fill in the phase entry in § 6 of the task doc with:
- **Commit SHA**
- **Files changed** — list each file
- **Tests** — frontend pass/fail counts, backend curl results, build status
- **Simulate review — manual test steps** — each marked ✅/❌
- **Success criteria** — each marked ✅/❌
- **Notes** — anything unexpected or follow-up items

Update the phase **Status** to `[x] Complete`.

---

## After All Phases — Fill § 7 Final Verification

- Check off each item in the verification checklist
- Copy each success criterion from § 1 and mark ✅/❌ with evidence
- Set the task doc **Status** to `Complete`

**Do not implement multiple phases in one response.**
