# Plan: Budget-based restocking tab

## Context

You add a **Restocking** tab for the workshop (Option A). You set a budget with a slider. The app recommends demand forecast items to restock within that budget. **Place Order** submits the order. The submitted order then shows in a new **Submitted Orders** section on the **Orders** tab, with its delivery lead time.

Exploration found three gaps:

- Demand records in `server/data/demand_forecasts.json` have no unit cost. Only 1 of 9 SKUs matches `inventory.json`.
- No data has a lead time.
- The server has no POST endpoints.

Decisions you made:

- Add `unit_cost` and `lead_time_days` to each demand record.
- The slider range comes from the data.
- Selection is greedy by priority, full items only.
- Submitted orders live in server memory.

## Approach

The server owns the selection logic, so pytest can check it. The slider calls the server when you release it. On submit, the client sends only the budget. The server recomputes the order from its own data, so it never trusts prices from the client.

### Selection rule

1. For each demand record, set `quantity = max(forecasted_demand - current_demand, 0)`. Skip records where the quantity is 0.
2. Sort by trend (`increasing`, then `stable`, then `decreasing`). Then sort by gap, largest first.
3. Walk the sorted list. Add each item whose line total fits the remaining budget. Skip items that do not fit, and keep walking.
4. Set `max_budget` to the total cost of all restockable items. The slider uses `max_budget` as its upper limit.

The order lead time is the largest `lead_time_days` of its items. The expected delivery date is today plus that lead time.

## Implementation steps

### Set up the workspace

1. Run `/board-start inventory-restocking "Budget-based restocking tab"` with actor id `claude-code/inventory-management`.
2. Use the native `EnterWorktree` tool to create the worktree on branch `feature/restocking` from `new_features`.
3. In the worktree, run `cd client && npm install`. Then run `cd tests && uv run pytest` (or the repo's pytest command) to get a clean baseline.

### Change the backend

1. In `server/data/demand_forecasts.json`, add `unit_cost` (float) and `lead_time_days` (int) to all 9 records. Use believable values, for example $12 to $180 and 5 to 21 days.
2. In `server/main.py`, add the two fields to `DemandForecast` (line 84). `GET /api/demand` then returns them with no other change.
3. In `server/mock_data.py`, add `restock_orders = []` next to `purchase_orders` (line 36). Import it in `main.py` line 5.
4. In `server/main.py`, add these models: `RestockLine`, `RestockRecommendation`, `RestockOrder`, and `CreateRestockOrderRequest` (`budget: float`, `gt=0`).
5. Add a pure function `recommend_restock(budget)` that applies the selection rule. Comment the sort order and the skip-and-continue behavior.
6. Add these endpoints, following the existing `@app.get(..., response_model=...)` pattern:
   - `GET /api/restock/recommendations?budget=<float>` returns the recommendation.
   - `POST /api/restock-orders` recomputes the recommendation. It returns HTTP 400 if no item fits. Otherwise it appends a `RestockOrder` with status `Submitted` to `restock_orders` and returns it.
   - `GET /api/restock-orders` returns all orders, newest first.

### Change the frontend

Delegate all `.vue` work to the `vue-expert` subagent, as `CLAUDE.md` requires.

1. In `client/src/api.js`, add `getRestockRecommendations(budget)`, `createRestockOrder(budget)`, and `getRestockOrders()`. Copy the `createPurchaseOrder` pattern (lines 97 to 100).
2. Create `client/src/views/Restocking.vue`. Use the Options API with `setup()`, as `Orders.vue` does. It contains these parts:
   - A `.page-header`.
   - A `.card` with a native `<input type="range">`. It updates the shown budget on `input` and calls the API on `change`. The initial value is half of `max_budget`.
   - A `.stats-grid` with budget, total cost, remaining budget, and item count.
   - A `.table-container` table with SKU, name, trend badge, quantity, unit cost, line total, and lead time.
   - A **Place Order** button. It is disabled when no item is selected or while a request runs. On success it shows a confirmation with a link to **Orders**.
3. In `client/src/main.js`, import `Restocking` and add the route `/restocking`.
4. In `client/src/App.vue` (lines 9 to 28), add a `router-link` that uses `t('nav.restocking')`.
5. In `client/src/views/Orders.vue`, add a second `.card` after line 76 named **Submitted Orders**. It loads `getRestockOrders()` once on mount. The global filters do not apply to it, because restock orders have no warehouse or month. Add a comment that says so. Columns are order ID, submitted date, item count, total cost, lead time in days, expected delivery, and a status badge. Show an empty-state row when no orders exist.
6. In `client/src/locales/en.js` and `ja.js`, add `nav.restocking`, a `restocking.*` block, and `orders.submittedOrders`, `orders.leadTime`, and `orders.noSubmittedOrders`.

Reuse these existing helpers:

- `formatCurrency` from `client/src/utils/currency.js`.
- `t` and `currentCurrency` from `client/src/composables/useI18n.js`.
- The global classes `.card`, `.stats-grid`, `.stat-card`, `.badge`, `.table-container`, `.loading`, and `.error` from `App.vue`.

### Add backend tests

Use the `backend-api-test` skill. Create `tests/backend/test_restocking.py`. Add an autouse fixture that clears `restock_orders` after each test, because module-level lists leak between tests. Cover these cases:

- `/api/demand` records include `unit_cost` and `lead_time_days`.
- The total cost of a recommendation never exceeds the budget, for several budgets.
- A budget equal to `max_budget` selects every restockable item.
- Items with an `increasing` trend come before other items.
- A budget of 0 is rejected. A budget too small for any item returns HTTP 400 on POST.
- POST returns an order with the correct lead time and expected delivery date. A later GET lists that order.

## Verification

1. Run the backend tests from the worktree. All existing tests and the new tests pass.
2. Start the backend with `cd server && uv run python main.py`. Start the frontend with `cd client && npm run dev`.
3. Use the Playwright MCP tools at `http://localhost:3000`:
   1. Open **Restocking**. Move the slider. The table and totals change, and the total never exceeds the budget.
   2. Click **Place Order**. A confirmation appears.
   3. Open **Orders**. The **Submitted Orders** section shows the order with its lead time and expected delivery date.
   4. Switch the language to Japanese. The new labels translate.
   5. Check the browser console for errors.
4. Run the `code-reviewer` subagent on the diff.
5. Run `/board-report --project inventory-restocking` with the branch link.

## Out of scope

- Editing quantities or items before you submit. Add this if the workshop iteration asks for it.
- Persisting orders to disk. All app data is in memory today.
- Connecting restock orders to the existing `PurchaseOrder` model and backlog.
- Committing `.agent-board.json` or `docs/architecture.html`. Leave both untracked.
