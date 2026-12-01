---
message: The Catalyst Components app is seven views on a Vue client that call 17 FastAPI routes over seven JSON files, with one write path for restock orders.
audience: developers who join the Catalyst Components inventory project
headline: The app at a glance
subhead: Catalyst Components inventory, December 2026
theme: arctic-fox
aspect: "16:9"
sections:
  - label: Seven views
    visual: icons
    points: ["Overview, Inventory, Orders, Finance", "Demand Forecast, Restocking, Reports", "Four shared filters on every view"]
  - label: One write path
    visual: process
    points: ["Budget slider picks items", "Place Order posts the budget", "Server recomputes, stores in memory"]
  - label: Seven JSON files
    visual: icons
    points: ["Inventory, orders, demand, backlog", "Spending, transactions, purchase orders", "Loaded once at server start"]
  - label: Known gaps
    visual: icons
    points: ["No /api/tasks route (404)", "PurchaseOrderModal never built", "Backlog view has no nav tab"]
---
