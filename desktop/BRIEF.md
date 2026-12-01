# Brief: Tauri desktop version of the inventory app

Goal: a Tauri 2 desktop app for the Catalyst Components inventory app, in this worktree
(branch feature/tauri-desktop, based on new_features). It reuses the Vue 3 client in client/
and calls the existing FastAPI REST backend at http://localhost:8001 (no new backend, no
Rust re-implementation of the API).

Reference project (read it, copy its patterns, do not edit it):
/Users/richardhightower/clients/spillwave/src/motion
- src-tauri/Cargo.toml: tauri 2.9, tauri-plugin-log, optional `mcp-bridge` feature that pulls
  tauri-plugin-mcp-bridge 0.12 only for agent-driven test builds.
- src-tauri/tauri.conf.json, src-tauri/tauri.mcp.conf.json, src-tauri/mcp-bridge.capability.json,
  src-tauri/capabilities/: how the window, CSP, and the MCP bridge capability are set up.
- package.json scripts: "tauri", "tauri:mcp" (tauri dev --features mcp-bridge --config
  src-tauri/tauri.mcp.conf.json), "verify". .mcp.json: @hypothesi/tauri-mcp-server@0.12.0.
- tests/ and e2e/ + playwright.config.ts: how motion tests the UI; cargo tests in src-tauri.
- CLAUDE.md / AGENTS.md / docs/: any notes on Tauri testing and the MCP bridge.

Requirements:
1. Put the Tauri project in client/src-tauri (so `npm run tauri dev` from client/ works and the
   Vite dev server on a free port such as 1420 is the devUrl; frontendDist ../dist).
   Product name "Catalyst Inventory", identifier com.spillwave.catalyst-inventory.
2. Icon: desktop/icon-source/icon-1024.png (made with imagen). Generate all sizes with
   `npx tauri icon desktop/icon-source/icon-1024.png -o client/src-tauri/icons`.
3. Desktop look and feel, without breaking the web version: detect Tauri
   (window.__TAURI_INTERNALS__) and add a `desktop` class on <html>. In desktop mode: system
   font stack, a compact native-style title/tool bar, no web-page margins, sidebar or tab bar
   that feels like a desktop app, `user-select: none` on chrome, native-looking controls.
   Dark mode and light mode: follow prefers-color-scheme by default, plus a toggle
   (System / Light / Dark) saved in localStorage. Implement with CSS variables so both the web
   and desktop builds get dark mode; check contrast. Keep the "No emojis in UI" rule.
4. API base URL: keep http://localhost:8001/api (api.js and any direct calls). Make it
   configurable through VITE_API_BASE_URL with that default. Configure the Tauri CSP /
   capabilities so the webview can call http://localhost:8001. Show a clear error state with a
   Retry button if the backend is down.
5. MCP bridge exactly like motion: optional cargo feature `mcp-bridge`, tauri.mcp.conf.json,
   mcp-bridge capability, npm script "tauri:mcp". Add the tauri MCP server to the repo .mcp.json
   (keep the existing playwright and github entries).
6. Tests, following motion:
   - cargo test in client/src-tauri (at least a smoke test of the builder/config).
   - Playwright e2e for the desktop UI against the Vite dev server with the desktop class forced
     (dark and light), covering: every nav tab loads, theme toggle persists, backend-down error.
   - Drive the real Tauri app: build/run with `npm run tauri:mcp` and use the tauri MCP tools
     (mcp__tauri__*) to open the window, click through every tab, toggle the theme, and take
     screenshots. Save screenshots to desktop/screenshots/ (light and dark, at least Overview,
     Inventory, Orders, Restocking, Reports). If the MCP route fails, say exactly why and fall
     back to a screenshot method that still shows the real app window.
   - `cargo build` / `npx tauri build --debug` must succeed (a .app bundle on macOS).
7. Docs: desktop/README.md: prerequisites, dev, build, test, MCP usage, known limits.
   Add a short "Desktop app" section to the root README.md.
8. The backend already runs on 8001 and a web frontend on 3000 from other folders. Do not stop
   them. Use other ports for your own Vite server. Stop any process you start when you finish.
9. Do not commit or push. At the end, print a summary: files added/changed, every test command
   and its result, the screenshots made, and anything that does not work.
