# Inventory management audit: prioritized action plan

This plan lists 36 findings from a read-only audit of the inventory management
app. Each finding has a severity, an effort, an owner area, and file and line
evidence. Do the work in the rank order of the action plan table.

- **Date:** 2026-12-01
- **Branch:** `feature/agent-team-audit` at commit `a026621`
- **Scope:** `server/`, `client/src/`, `client/index.html`, and repository configuration
- **Method:** code reading by three auditors, plus GET-only `curl` calls to the running API

## Summary

| Severity | Count | Main themes |
|---|---|---|
| Critical | 0 | SEC-1 started at Critical. The challenge round lowered it to High. |
| High | 6 | No API authentication, keyboard access blocked in menus, modals, and rows, wrong yen amounts, and a dead **Create PO** button |
| Medium | 23 | CORS, data exposure, unbounded order lists, refetch waste, error states, i18n gaps, contrast, and a month calculation bug. One of these, SEC-4, is in the main checkout only. |
| Low | 7 | Input validation, security headers, public API docs, and small frontend costs |

Effort: S is less than half a day, M is one to three days, L is more than three days.

## Read this before you act

The API on `http://localhost:8001` does not run this branch's code. Its
`openapi.json` lists `GET /api/restock/recommendations` and
`GET` and `POST /api/restock-orders`. These routes exist only in the main
checkout's `server/main.py` (lines 243 to 276). They do not exist in this
branch. Every `curl` result in this plan comes from the main checkout's
server. The line numbers come from this branch. The payload numbers still
apply, because the main checkout's `/api/orders` route also has no
pagination and no compression.

## Rating rules

- Severity rates the code as it would run if you deployed it today with its
  current data source.
- Impact that users see today sets the severity. Impact that only appears at a
  larger data scale lowers the rating by one level.
- When two teammates disagreed after one exchange, the team lead decided. The
  [How the team worked](#how-the-team-worked) section records each decision.

## Action plan

Rank order: severity first. Within a severity, items that break a feature or
block a user come first, then small-effort items. Items that share one fix are
merged, and the table lists all of their IDs.

### High

| Rank | ID | Finding | Evidence | Effort | Owner | Fix |
|---|---|---|---|---|---|---|
| 1 | UX-13, PERF-13 | The **Create PO** button does nothing. The modal that it opens does not exist, and the backend has no purchase order route. | `client/src/views/Dashboard.vue:212-218` (button), `:653-656` (`showPOModal = true`), `:289-295` (`<PurchaseOrderModal>`), `:305-313` (only two modals imported). No `Purchase*.vue` file exists. `client/src/api.js:97-105` calls `/purchase-orders`. `server/main.py` has no such route. | M | both | Hide the button now (S). Then build and register `PurchaseOrderModal.vue` and add `POST /api/purchase-orders` and `GET /api/purchase-orders/{id}`. |
| 2 | UX-4 | In Japanese, most views put a yen sign on USD amounts with no conversion. The Dashboard converts at 150 yen per dollar, so the same amount shows two values 150 times apart. | `client/src/views/Inventory.vue:63-64`, `client/src/components/InventoryDetailModal.vue:72,78`, `CostDetailModal.vue:19`, `ProductDetailModal.vue:50`, `client/src/views/Spending.vue:93-96,115,157`. Compare `Dashboard.vue:51` and `client/src/utils/currency.js:3-8`. `Reports.vue:31-32` hardcodes `$`. | S | frontend | Send every money value through `formatCurrency` in `utils/currency.js`. |
| 3 | UX-2 | Keyboard users cannot use the language switcher or the profile menu. The items react only to `mousedown`, and the menu closes on `blur`. | `client/src/components/LanguageSwitcher.vue:39` and `:78-83`. `client/src/components/ProfileMenu.vue:39,50,64`. | S | frontend | Use `@click`. Close on Escape and on focus leaving the menu. Add `aria-expanded` and `aria-haspopup`. WCAG 2.1.1, 4.1.2. |
| 4 | UX-3 | Clickable table rows, cells, and chart bars have no keyboard access. | `client/src/views/Inventory.vue:52-57` (`tr @click`), `Dashboard.vue:191-206` (8 `td @click` cells), `Spending.vue:92` (`div.stacked-bar @click`). | S | frontend | Put a `<button>` in the ID or SKU cell, or add `tabindex="0"`, `role="button"`, and Enter and Space handlers. WCAG 2.1.1. |
| 5 | UX-1 | The six modals have no dialog role, no Escape close, no focus trap, and no focus return. | `client/src/components/InventoryDetailModal.vue:4-5`. The same pattern is at lines 4-5 of `BacklogDetailModal.vue`, `CostDetailModal.vue`, `ProductDetailModal.vue`, `TasksModal.vue`, and `ProfileDetailsModal.vue`. A search for `role=` and `aria-` in `client/src` finds no matches. | M | frontend | Make one `BaseModal` component with `role="dialog"`, `aria-modal="true"`, and `aria-labelledby`. Close it on Escape and move focus in and back out. WCAG 2.1.1, 2.4.3, 4.1.2. |
| 6 | SEC-1 | No API endpoint has authentication or authorization. All cost, spending, and customer data is public to anyone who can reach the port. | `server/main.py:124-305`. No route has a `Depends` security dependency. | M | backend | Add an auth dependency on an `APIRouter` (OAuth2 or JWT, or a gateway). Add role checks on the cost and spending routes. Do this before any deployment. |

### Medium

| Rank | ID | Finding | Evidence | Effort | Owner | Fix |
|---|---|---|---|---|---|---|
| 7 | BUG-1 | Monthly revenue puts some orders in the wrong month for every user outside UTC. `order_date` has a time and no zone, so the browser reads it as local time, and `toISOString()` converts it to UTC. A Pacific time order at 8 p.m. on January 31 counts as February. | `client/src/views/Spending.vue:273`. Line 235 has the same pattern, but transaction dates have no time part, so they do not shift. Data sample: `"order_date": "2025-01-08T10:19:00"` in `server/data/orders.json`. | S | frontend | Take the month from the string with `order.order_date.slice(0, 7)`. |
| 8 | UX-9 | The tasks feature cannot work. The backend has no `/tasks` route, and every create, delete, or toggle fails without a message. The form clears before the call, so the user loses the typed task. | `client/src/App.vue:91` calls `api.getTasks()` on every page load (404 at runtime). `client/src/api.js:77-95`. `client/src/components/TasksModal.vue:157-166`. `App.vue:102-104,123-125,144-146` only call `console.error`. | M | both | Add the `/api/tasks` routes or remove the feature. Clear the form only on success. Show an inline error. |
| 9 | UX-8 | Error and empty states fail the user. No view resets its error, so an old error stays after a later load succeeds. The raw `err.message` shows, with no retry. A bad month or quarter returns all data with no error. | `client/src/views/Inventory.vue:8-9,162`, `Dashboard.vue:578`, `Orders.vue:121`, `Demand.vue:158`, `Backlog.vue:127`, `Spending.vue:367`. Empty table at `Inventory.vue:52`. Backend: `server/main.py:22-31` and `:38-45`. | S | both | Reset the error at the start of each load. Show a translated message with a **Retry** button and a "no results" row. See SEC-6 for the backend part. |
| 10 | PERF-9 | Every refetch removes and rebuilds the whole page. The search box loses focus and the scroll position resets. | `client/src/views/Dashboard.vue:7-9`, `Inventory.vue:8-10` (search box at line 18), `Orders.vue:8-10`. | S | frontend | Show the full loading state only on the first load. On a refetch, keep the old content and show a small spinner. |
| 11 | UX-12 | Informative text uses `#94a3b8` on white, a contrast of about 2.6:1. | `client/src/views/Dashboard.vue:1013` (`.line-y-axis`), `:1080` (`.no-data`), `Spending.vue:628` (axis labels), `Inventory.vue:292` (placeholder that is the only label). | S | frontend | Use `#64748b`, which gives about 4.76:1. WCAG 1.4.3. |
| 12 | UX-10 | Inputs and icon buttons have no accessible name. | `client/src/components/FilterBar.vue:6-7,25-26,35-36,47-48` (`<label>` without `for`, `<select>` without `id`). `client/src/views/Inventory.vue:18-23` (placeholder only). Close buttons at `InventoryDetailModal.vue:8-12` and `TasksModal.vue:8-12`. Checkbox at `TasksModal.vue:80-86`. | S | frontend | Use `for` and `id`, or a wrapping `<label>`. Add `aria-label` to the search, close, and reset buttons. WCAG 1.3.1, 3.3.2, 4.1.2. |
| 13 | UX-6 | `<html lang>` stays `en` when the locale changes to Japanese, so screen readers read Japanese with an English voice. | `client/index.html:2`. `client/src/composables/useI18n.js:60-65` (`setLocale` never sets `document.documentElement.lang`). | S | frontend | Set `document.documentElement.lang` in `setLocale` and at startup. WCAG 3.1.1, 3.1.2. |
| 14 | SEC-3 | CORS accepts any origin and allows credentials. Any site that a user visits can read the local API through the user's browser. | `server/main.py:50-56` (`allow_origins=["*"]`, `allow_credentials=True`). `curl -X OPTIONS` with `Origin: https://evil.example` returns that origin and `allow-credentials: true`. | S | backend | Read an allow list from the environment (`http://localhost:3000`). Set `allow_credentials=False`. Allow only the methods in use. Becomes High if you add cookie or session auth without this fix. |
| 15 | SEC-5 | The API listens on all network interfaces. With SEC-1, anyone on the same network can read all data. | `server/main.py:309` (`host="0.0.0.0"`). | S | backend | Default to `127.0.0.1`. Allow an override from the environment. |
| 16 | SEC-2 | Client-side auth is only for display. `isAuthenticated` is always true and nothing reads it. **Logout** only shows an alert. A hardcoded profile with an email and phone number ships in the bundle. | `client/src/composables/useAuth.js:92` (`ref(true)`), `:94-98` (logout), `:5-11` (profile). There is no router guard. | M | frontend | Add a real session or token flow with a router `beforeEach` guard. Remove the hardcoded profile. Do this together with SEC-1. |
| 17 | SEC-11 | Dependencies are not pinned, and no lockfile is committed. The GitHub MCP server, which receives a token, runs unpinned. | `server/requirements.txt:1-3` and `server/pyproject.toml:7-9` (`>=` only). `client/package.json:14-20` (caret ranges). `.gitignore:17,32,33` (lockfiles ignored). `.mcp.json:8,20`. `.claude/mcp-config.json:6` (`@latest`). | S | both | Pin the MCP package versions and pin actions to SHAs. If you commit a lockfile, generate it against the public registry, because `CLAUDE.md` ignores `client/package-lock.json` on purpose. |
| 18 | SEC-8 | Responses expose cost data with no field control, and order IDs are sequential. | `server/main.py:67` (`unit_cost`), `:75` (`items: List[dict]` passes any field). Routes at `:182` and `:210-228` have no `response_model`. `/api/orders/{order_id}` at `:156-162` is easy to enumerate. | M | backend | Add a typed `response_model` on each route. Restrict cost and spending data by role. Use IDs that are not sequential. |
| 19 | PERF-1, SEC-7 | `/api/orders` returns all orders on every call, with no pagination, no compression, and full Pydantic validation. Today this is 110,035 bytes in 3.2 ms. It grows about 440 bytes per order. | `server/main.py:144-154`. Middleware at `:50-56` is CORS only, with no `GZipMiddleware`. | M | backend | Add `GZipMiddleware`. Add `limit` and `offset` with a hard maximum. Add a rate limit at the gateway. |
| 20 | PERF-2 | The **Spending** page downloads every order without filters to compute monthly revenue. `/api/reports/monthly-trends` already returns that data in 1,000 bytes. | `client/src/views/Spending.vue:358`. The result feeds only the computed values at `:266-290` and `:312-340`. | S | frontend | Use `/api/reports/monthly-trends`. This also removes the BUG-1 code path. |
| 21 | PERF-3 | The Dashboard refetches four endpoints on every filter change, including ones that the filter does not affect. | `client/src/views/Dashboard.vue:566-571`. The watcher at `:676-678` covers all four filters. The summary call feeds only `total_orders_value` (`:51-54`). | S | frontend | Drop the summary call and sum the orders that you already have. Fetch the backlog once. Refetch inventory only on a warehouse or category change. |
| 22 | PERF-6 | Date formatting calls `useI18n()` for each table cell, and each call creates three new computed values. | `client/src/views/Orders.vue:146-154` (two calls per row at `:69-70`), `Dashboard.vue:637`, `Demand.vue:194`. `client/src/composables/useI18n.js:67,69,120`. | S | frontend | Call `useI18n()` once in `setup`. Keep one `Intl.DateTimeFormat` for each locale in a computed value. |
| 23 | PERF-5 | The top products table scans the full inventory for each order line item, and the sort parses two dates for each comparison. | `client/src/views/Dashboard.vue:501` (`inventoryItems.value.find` in a nested loop), `:537-538`. | S | frontend | Build a `Map` by SKU once. Compare the ISO date strings directly. |
| 24 | PERF-4 | Views do not cancel old requests, so an old response can replace a newer one. Dashboard, Orders, and Spending each fetch the same orders list again. | `client/src/views/Dashboard.vue:561-582`, `Orders.vue:108-125`, `Inventory.vue:152-166`, `Demand.vue:142-162`, `Backlog.vue:111-131`. | M | frontend | Ignore responses older than the latest request, or use `AbortController`. Add a small cache for each URL in `api.js`. |
| 25 | PERF-7 | The Orders table renders every row, and the status counts filter the full list four times for each render. | `client/src/views/Orders.vue:48`, `:14-26`, `:132-134`. | M | both | Compute the counts once. Paginate together with PERF-1. |
| 26 | UX-5 | Many strings are hardcoded in English and do not use `useI18n`. The whole **Reports** page is English only. | `client/src/views/Reports.vue:4-5,8,14,20-24`, `client/src/App.vue:26`, `InventoryDetailModal.vue:7,35,39,99,145-151`, `Spending.vue:93-96` and the `alert()` near `:451`, `TasksModal.vue:88`, `FilterBar.vue:62`. Error strings at `Inventory.vue:162`, `Dashboard.vue:578`, `Orders.vue:121`. | M | frontend | Move the strings into `locales/en.js` and `locales/ja.js`. Use `t()`. |
| 27 | UX-11 | Charts and status use color only, with no text alternative. | `client/src/views/Dashboard.vue:87` (donut `<svg>` with no `role` or `aria-label`), `:108-111` (legend without counts). `Spending.vue:93-96` (values only in a hover `title`). `InventoryDetailModal.vue:64` (red or green only). | M | frontend | Add `role="img"` and an `aria-label` summary. Show counts in the legend. Add a data table that only screen readers see. WCAG 1.1.1, 1.4.1. |
| 28 | UX-7 | The layout has no breakpoints. The header has a fixed height and does not wrap, so it cannot fit at phone width. Nobody checked this at runtime. | `client/src/App.vue:194-201` (`height: 70px`, no wrap), `:238-239` (tab padding), `:274` (`padding: 2rem`). `client/src/` has no `@media` rules. | M | frontend | Add a breakpoint near 768 px with a tab row that wraps or scrolls, and smaller gutters. WCAG 1.4.10. Raise to High if a check at 320 to 768 px shows the navigation cannot be used. |

### Low

| Rank | ID | Finding | Evidence | Effort | Owner | Fix |
|---|---|---|---|---|---|---|
| 29 | SEC-6 | Filter parameters have no validation. A bad month or quarter returns all data, and an unknown status returns `[]`. No injection path exists. | `server/main.py:17-31` (substring match, fallback `return items` at `:31`), `:33-47`. `curl "...?month=Q9-2099"` returns all 110,035 bytes. | S | backend | Use `Literal` or `Enum` types, the pattern `^\d{4}-\d{2}$\|^Q[1-4]-\d{4}$`, and `max_length`. Return 422 for unknown values. |
| 30 | PERF-10 | **Reports** logs whole datasets to the console inside functions that run on each render. It also makes its two requests one after the other. | `client/src/views/Reports.vue:145-176` (logs at `:158` and `:164` print whole arrays), `:215,243,256`, `:258-263`. `Spending.vue:451` logs each clicked transaction. | S | frontend | Remove the logs. Make the maximum a computed value. Run both requests with `Promise.all`. |
| 31 | SEC-9 | Responses have no security headers, and the API URL is hardcoded to plain HTTP. **Reports** calls axios directly and does not use `api.js`. | `client/src/api.js:3`. `client/index.html` has no CSP. `client/src/views/Reports.vue:155-171`. | S | both | Add header middleware or a reverse proxy. Read `VITE_API_BASE_URL` from the environment and use it in `Reports.vue` too. |
| 32 | SEC-10 | `/docs`, `/redoc`, and `/openapi.json` are public and list every route. | `server/main.py:7` (`FastAPI()` defaults). | S | backend | Set `docs_url`, `redoc_url`, and `openapi_url` to `None` outside development. |
| 33 | PERF-12 | All views and both locale files load at startup. | `client/src/main.js:4-9` (static imports of six views). `client/src/composables/useI18n.js:2-3`. | S | frontend | Load each route with `() => import(...)`. Load the second locale only when the user selects it. |
| 34 | PERF-8 | Large lists that never change are deeply reactive. | `client/src/views/Dashboard.vue:319`, `Orders.vue:97`, `Spending.vue:195`. | S | frontend | Use `shallowRef` for orders and inventory. Keep `ref` for the backlog, because `Dashboard.vue:665-671` changes its items. |
| 35 | PERF-11 | The server recomputes totals over data that never changes on each request. | `server/main.py:182-208` (summary), `:230-274` (quarterly), `:276-305` (monthly trends). | S | backend | Compute the totals at startup, or cache the endpoints that take no filters. |

### Outside this branch

| Rank | ID | Finding | Evidence | Severity | Effort | Owner | Fix |
|---|---|---|---|---|---|---|---|
| 36 | SEC-4 | The main checkout has an unauthenticated `POST /api/restock-orders` that appends to an in-memory list with no size limit. With SEC-3, any web page can call it. | Main checkout `server/main.py:253-276`, `server/mock_data.py:39`. Not present in this branch. | Medium | M | backend | Add auth, strict CORS, and a rate limit. Cap or persist the list. Raise to High if it ships with SEC-1 still open. |

## Checked and clean

- **XSS:** `client/src` has no `v-html`, `innerHTML`, or bound `:href` or `:src`.
- **Server code:** no `eval`, `exec`, `subprocess`, or `pickle`.
- **Path traversal:** `/api/inventory/..%2F..%2Fmock_data.py` returns 404.
- **Secrets:** `.env.example` is empty. The MCP token comes from an environment variable. The workflows use `secrets.*`.
- **Locale input:** `useI18n.setLocale` accepts only locales that exist.

## How the team worked

### Agent type

The team used ordinary subagents, not agent-team teammates.

- The untracked `.claude/settings.json` in this worktree sets
  `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` to `1`. The session did not give
  permission to print the variable, so its runtime value is not confirmed.
- This session had no tool to create a team. The lead started three named
  `general-purpose` subagents with the Agent tool: `security-auditor`,
  `performance-analyst`, and `ux-reviewer`. The agent list showed all three
  under **Subagents**.
- The subagents sent findings and challenges directly to each other with
  `SendMessage`. They did not send them through the lead.
- The session denied Playwright and Bash to `ux-reviewer`. Its findings come
  from code reading only. `security-auditor` and `performance-analyst` read
  code and ran GET-only `curl` calls.
- The lead checked these evidence lines: CORS and `host` in `server/main.py`,
  `useAuth.js:92`, the `mousedown` handlers, `Dashboard.vue:289`,
  `Spending.vue:358`, the `@media` count, the task and purchase order routes in
  `api.js`, and the date formats in the data files. One line number changed:
  the `LanguageSwitcher.vue` handler is at line 39, not 38.
- The lead found that BUG-1 affects users west of UTC too, and that it affects
  only `order_date`.

### Process

1. Each subagent audited its area and sent its findings to the other two.
2. Each subagent read the peer findings and marked overlaps.
3. The lead started a challenge round. Each subagent sent one challenge
   message to each peer, and answered each challenge it received once.
4. The lead decided the two ratings that were still disputed after one
   exchange, and merged the duplicate findings.

### Severity ratings that changed

| ID | Before | After | Challenged by | Result |
|---|---|---|---|---|
| SEC-1 | Critical if deployed | High | `ux-reviewer`, `performance-analyst` | Accepted. The auditor rejected the reason from `ux-reviewer` ("it is a demo"). It accepted the reason from `performance-analyst`: every route in this branch is a read, so the impact is disclosure only. |
| SEC-2 | High if deployed | Medium | `ux-reviewer` | Accepted. Client-side auth enforces nothing, so it adds no exposure beyond SEC-1. |
| SEC-3 | High | Medium | `performance-analyst` | Accepted. The client sends no cookies and no auth header, so `allow_credentials=True` grants nothing more today. |
| SEC-7 | Low in the demo, Medium in production | Merged into PERF-1 | `performance-analyst` | Merge accepted. The proposal to raise it to High was rejected. |
| PERF-1 | High at scale, Low today | Medium | `security-auditor`, `ux-reviewer` | Disputed. One rating was agreed, but `performance-analyst` kept High. **Lead decision: Medium.** The data is a fixed file with no write path in this branch, and the large-scale figures are extrapolated. |
| PERF-2 | High | Medium | `security-auditor`, `ux-reviewer` | Accepted. The call runs in the same `Promise.all` as four others, so users see no delay today. |
| PERF-9 | Low or Medium | Medium | `ux-reviewer` | Accepted. Users see the lost focus and scroll position today. |
| UX-7 | High | Medium | `security-auditor`, `performance-analyst` | Accepted. The finding comes from CSS only, on a desktop-first dashboard. Reflow is WCAG level AA, below the level A keyboard failures. |
| UX-12 | Low | Medium | `performance-analyst` | Accepted. About 2.6:1 fails even the 3:1 minimum, on text that carries information. |
| UX-13, PERF-13 | New finding | High | `security-auditor` and `performance-analyst` proposed Medium | Disputed. `ux-reviewer` kept High. **Lead decision: High.** A primary action on the main page fails today. |

These ratings were challenged and did not change: UX-1, UX-2, UX-3, UX-4,
SEC-6, and SEC-11. UX-8 kept Medium, with new wording: a bad month or quarter
returns all data, not an empty list.

The lead merged these duplicates: SEC-7 into PERF-1, and PERF-13 into UX-13.
The lead also added two items from side notes. BUG-1 is the month shift that
`performance-analyst` found. The tasks 404 joins UX-9. The lead rated BUG-1
Medium. Nobody challenged that rating.

## Limits of this audit

- Nobody ran the frontend in a browser. UX-7 and the PERF-9 focus loss come
  from code reading.
- All `curl` results come from the main checkout's server, not this branch.
- `performance-analyst` did not measure the compressed size of
  `/api/orders`. The plan does not claim a number for it.
- Nobody tested a very long query string. The uvicorn header limits probably
  stop it.
