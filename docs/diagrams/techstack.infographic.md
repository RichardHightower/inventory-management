---
message: The app is a Vue 3 frontend that reads a FastAPI backend, which serves seven JSON files from memory with no database.
audience: developers who join the Catalyst Components inventory project
headline: Three layers, no database
subhead: Catalyst Components inventory app tech stack
theme: arctic-fox
aspect: "16:9"
sections:
  - label: Frontend
    visual: icons
    points: ["Vue 3 and vue-router 4", "Vite dev server, port 3000", "axios calls in api.js"]
  - label: Backend
    visual: icons
    points: ["Python FastAPI on uvicorn", "Port 8001, auto docs at /docs", "Pydantic 2 response models"]
  - label: Data
    visual: icons
    points: ["Seven JSON files in server/data", "Loaded once at startup", "Restart reloads and clears restock orders"]
  - label: Tooling
    visual: checklist
    points: ["uv for Python packages", "npm for the client", "pytest for backend tests"]
---
