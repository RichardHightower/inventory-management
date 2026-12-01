# Bug bounty: Reports page and Backlog page

This document lists every bug that the fix in this branch removes. It covers the
Reports page (`/reports`), its backend endpoints, and the Backlog page (stretch
goal). Line numbers refer to the files before the fix.

## Results

- Backend tests: `cd server && uv run pytest ../tests/backend -q` reports 51 passed.
  The new file `tests/backend/test_reports.py` adds 11 of them.
- Client build: `cd client && npx vite build` succeeds.
- The report endpoints stay backward compatible. The new query parameters are
  optional. Every old response field is still present.

## Reports page bugs

| # | File:line (before) | Symptom | Root cause | Fix |
|---|---|---|---|---|
| 1 | `client/src/views/Reports.vue:4-5, 8, 14, 20-24, 47, 68, 74-78, 107-119` | The page stays in English when you select Japanese. | The template has English text literals. The component does not use `useI18n`. | Every string uses `t()`. New `reports.*` keys in `en.js` and `ja.js`. |
| 2 | `client/src/App.vue:26` | The **Reports** nav tab stays in English. | The tab text is the literal `Reports`. No `nav.reports` key exists. | The tab uses `t('nav.reports')`. Added `nav.reports` in `en.js` and `ja.js`. |
| 3 | `client/src/views/Reports.vue:144-178`, `server/main.py:230-231, 276-277` | The page ignores the global filter bar. | The component does not use `useFilters` and does not watch the filters. The two endpoints accept no filter parameters. | The component sends `getCurrentFilters()` and reloads on each filter change. Both endpoints accept `warehouse`, `category`, `status`, and `month` and use the shared `apply_filters` and `filter_by_month`. Each card shows **No data available** when the filters match nothing. |
| 4 | `client/src/views/Reports.vue:145, 150, 155, 158, 161, 164, 167, 169, 172, 176, 215, 243, 256` | The browser console fills with debug logs. | `console.log` calls in the load code. `formatNumber`, `formatMonth`, and `getBarHeight` also log on every render, which gives many lines for each render. | Removed all `console.log` calls. A load failure logs one `console.error`. |
| 5 | `client/src/views/Reports.vue:28, 51, 82` | Vue can reuse the wrong row when the list changes (for example, after a filter change). | `v-for` uses the loop index as `:key`. | The keys are `q.quarter` and `month.month`. A `monthRows` computed property supplies the revenue of the previous month. |
| 6 | `client/src/views/Reports.vue:128, 156, 162` | The page fails if the API address changes. It does not use the shared API client. | The component imports `axios` and calls the hard-coded URL `http://localhost:8001`. | Added `api.getQuarterlyReports` and `api.getMonthlyTrends` in `client/src/api.js`. A shared `orderFilterParams` helper builds the query string for orders, dashboard, and reports. |
| 7 | `client/src/views/Reports.vue:31-32, 56, 85, 108, 112, 286-290` | In Japanese, the page shows `$` amounts. The other pages show `¥` amounts. | The template puts a literal `$` in front of each number. It does not convert the currency. | All money values use `formatCurrency(amount, currentCurrency)`, the same as the Dashboard. |
| 8 | `client/src/views/Reports.vue:214-240` | Amounts can show one cent low. For example, `1234.567` shows as `1,234.56`. | The custom `formatNumber` cuts the decimal string and does not round. | Deleted `formatNumber`. `formatCurrency` rounds correctly. |
| 9 | `client/src/views/Reports.vue:242-253` | Month labels stay in English (`Jan 2025`) in Japanese. A bad month string shows `undefined`. | `formatMonth` uses a hard-coded English month list and does no date check. | `formatMonth` uses `toLocaleDateString` with `ja-JP` or `en-US`. An invalid date returns the raw string. |
| 10 | `client/src/views/Reports.vue:307` | The growth rate shows `N/A` in English in Japanese. | Literal `'N/A'`. | Uses `t('reports.notAvailable')`. |
| 11 | `client/src/views/Reports.vue:151-173` | The error message is English only. After one failed load, the error stays on the page even if a later load succeeds. | The message is an English literal. The code never sets `error` back to `null`. | The load sets `error` to `null` first. The component stores the error as an i18n key and translates it at render time. The message follows a language change. |
| 12 | `client/src/views/Reports.vue:180-212, 255-271` | The page does more work than needed on each render. The summary values can go stale. | `getBarHeight` scans every month again for each bar (O(n²) for each render). `calculateSummaryStats` sets the summary values one time. Vue does not compute them from the data. | `totalRevenue`, `avgMonthlyRevenue`, `totalOrders`, `bestQuarter`, and `maxRevenue` are computed properties. |
| 13 | `client/src/views/Reports.vue:127-316` | None directly. The component does not follow the project standard. | It is the only view that uses the Options API. `client/CLAUDE.md` requires the Composition API. | Rewrote the component with `setup()`, the same as `Orders.vue` and `Dashboard.vue`. |
| 14 | `client/src/views/Reports.vue:107, 115` | The **Total Revenue (YTD)** and **Total Orders (YTD)** labels are wrong when you select a period filter. | The labels assume the full year. | The labels are **Total Revenue** and **Total Orders**. |
| 15 | `client/src/views/Reports.vue:407, 413` | None visible. | The `.bar-label` rule sets `margin-top` two times. | Removed the first `margin-top`. |
| 16 | `server/main.py:261` | The fulfillment rate is too low. Q3-2025 shows 54.8% and Q4-2025 shows 35.5%. | The calculation counts only `Delivered` orders as fulfilled. Orders that are `Shipped` (in transit to the customer) count as not fulfilled. Q3 has 20 such orders. | `fulfilled_orders` counts `Shipped` and `Delivered` orders. The rate is now 87.1% for Q3 and 48.4% for Q4. The response keeps `delivered_orders` and adds `fulfilled_orders`. |
| 17 | `server/main.py:261, 299` | A status in a different letter case does not count. | The code compares `status == 'Delivered'` with exact case. `apply_filters` compares in lower case. | Both endpoints compare the lower-case status. |
| 18 | `server/main.py:260, 298` | Revenue values can contain float noise, for example `123456.78000000001`. | The code adds floats and does not round the totals. | `total_revenue` and `revenue` are rounded to 2 decimals. |
| 19 | `server/main.py:239-248` | None visible. A new quarter needs a change in two places. | The quarter test is a chain of substring checks that copies `QUARTER_MAP`. | `MONTH_TO_QUARTER` is built from `QUARTER_MAP`. |

### Why Q4-2025 stays below 50%

The Q4 rate of 48.4% is correct for the data. In November and December 2025,
many orders are not shipped yet: 12 are `Backordered` and 16 are `Processing`.
These orders are not fulfilled, so the rate is low. The calculation is not the
cause.

## Backlog page bugs (stretch goal)

| # | File:line (before) | Symptom | Root cause | Fix |
|---|---|---|---|---|
| 20 | `client/src/views/Backlog.vue:4-5, 8, 13, 17, 21, 25, 32, 36, 43-50, 62, 67` | The page stays in English when you select Japanese. | The template has English text literals. The component does not use `useI18n`. | Every string uses `t()`. New `backlog.*` keys in `en.js` and `ja.js`. The table headers use the existing `dashboard.inventoryShortages.*` keys. |
| 21 | `client/src/views/Backlog.vue:72` | The priority badge shows the raw value in lower case (`high`) in every language. | The template prints `item.priority`. | Uses `t('priority.' + item.priority)`. |
| 22 | `client/src/views/Backlog.vue:57` | Item names stay in English in Japanese. The other pages translate them. | The template prints `item.item_name`. | Uses `translateProductName(item.item_name)`. |
| 23 | `client/src/views/Backlog.vue:113, 127` | The error message is English only. A past error stays on the page. | English literal. The code never sets `error` back to `null`. | Same fix as bug 11. |
| 24 | `client/src/views/Backlog.vue:34-36` | The empty state shows a check-mark symbol. The design system does not allow emoji in the UI. | Literal `✓` and inline styles. | Removed the symbol. Moved the styles to a scoped `.empty-state` class. |
| 25 | `client/src/main.js:10-20` | You cannot open the Backlog page. | The router has no route for `Backlog.vue`. | Added the `/backlog` route. This branch adds no nav tab, because a new tab is a product decision. |

## Issues found but not fixed

These issues are outside the Reports and Backlog pages. They are not changed in
this branch.

- `client/src/views/Spending.vue:451` writes a `console.log` on each
  transaction click.
- `client/src/views/Dashboard.vue:340-341` uses fixed values for **Orders
  Fulfilled** (187) and **Order Fill Rate** (96.8%). These values do not come
  from the data and do not change with the filters.
- `server/data/orders.json` has 8 `Delivered` orders with no `actual_delivery`
  date.
- A fast series of filter changes can show the result of an older request.
  `Orders.vue`, `Dashboard.vue`, and `Reports.vue` all have this race. The fix
  is to ignore a response that is not from the latest request.

## Files changed

- `server/main.py`
- `tests/backend/test_reports.py` (new)
- `client/src/api.js`
- `client/src/App.vue`
- `client/src/main.js`
- `client/src/locales/en.js`
- `client/src/locales/ja.js`
- `client/src/views/Reports.vue`
- `client/src/views/Backlog.vue`
- `docs/bug-bounty-reports.md` (new)

## Browser check (main session)

The worktree backend ran on port 8003, and the worktree client ran on port 3003. The client pointed at port 8003 only during the test, and that change was reverted afterward.

- **Filters:** setting Location to San Francisco changed Q1-2025 from 62 orders and $8,653,365 to 20 orders and $1,974,427.
- **Japanese:** the title shows パフォーマンスレポート. The nav tab shows レポート. Amounts are in ¥, and the filter labels are in Japanese.
- **Console:** after a reload, a filter change, and a language change, the console has no "Formatting" log lines.
- **Backlog page (`/backlog`):** all labels and priorities are in Japanese. Product names in the table, for example "Oil Filter Cartridge", stay in English.
