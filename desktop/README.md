# Catalyst Inventory desktop app

Catalyst Inventory is a Tauri 2 desktop app for the inventory system. It puts the Vue 3 client from `client/` in a native window. It calls the FastAPI backend at `http://localhost:8001/api`. It has no backend of its own and no Rust copy of the API.

The Tauri project is in `client/src-tauri`. The same Vue code builds the web app and the desktop app. The desktop look applies only inside the Tauri webview.

## Prerequisites

- Rust 1.77.2 or later (`rustup`). The app was built with Rust 1.93.1.
- Node.js 20.19 or later, or 22.12 or later.
- macOS: Xcode Command Line Tools (`xcode-select --install`).
- Linux: the Tauri system packages (`webkit2gtk-4.1`, `libayatana-appindicator3`, and others). See the Tauri prerequisites guide.
- The FastAPI backend, running on port 8001:

  ```bash
  cd server
  uv run python main.py
  ```

Install the client packages once:

```bash
cd client
npm install
```

## Run in development

1. Start the backend on port 8001.
2. From `client/`, start the app:

   ```bash
   npm run tauri dev
   ```

The command starts Vite on port 1420 (`npm run dev:desktop`) and opens the **Catalyst Inventory** window. Port 3000 stays free for the web frontend. Vite hot reload works in the window.

To use a different backend, set `VITE_API_BASE_URL` before you start:

```bash
VITE_API_BASE_URL=http://localhost:9001/api npm run tauri dev
```

Add the new origin to `connect-src` in `client/src-tauri/tauri.conf.json` (`csp` and `devCsp`). Otherwise the webview blocks the requests.

## Build

From `client/`:

```bash
npx tauri build --debug   # debug build, faster
npx tauri build           # release build
```

The macOS output is `client/src-tauri/target/debug/bundle/macos/Catalyst Inventory.app`. The release build writes to `target/release/bundle/` instead.

`bundle.targets` in `tauri.conf.json` is `["app"]`, so the default build makes only the `.app`. To make a disk image too, run this command from a logged-in desktop session:

```bash
npx tauri build --debug --bundles dmg
```

The DMG script controls Finder and mounts a disk image. In an agent or SSH session it can fail intermittently at `bundle_dmg.sh`. The bundle loads the built files from `client/dist`. It still needs the backend on port 8001.

### Regenerate the icons

The source icon is `desktop/icon-source/icon-1024.png`. From the repository root:

```bash
npx --prefix client tauri icon desktop/icon-source/icon-1024.png -o client/src-tauri/icons
```

## Desktop look and feel

`client/src/main.js` checks for `window.__TAURI_INTERNALS__`. Tauri 2 sets this value only in its webview. If the value exists, `main.js` adds the `desktop` class to `<html>`. The `html.desktop` rules in `client/src/theme.css` and `client/src/App.vue` then apply:

- The system font stack and a 14 px base size.
- An overlay title bar. The header is a compact toolbar that you can drag to move the window. The macOS window buttons sit in the left padding.
- No page margins. Only the content area scrolls.
- `user-select: none` on the app chrome. Table text stays selectable.

### Change the theme

Use the **System**, **Light**, and **Dark** control in the header. **System** follows the OS setting and changes when the OS setting changes. The app saves the choice in `localStorage` under the key `catalyst-theme`. Both the web app and the desktop app have the theme control.

All colors come from CSS variables in `client/src/theme.css`. A Playwright test checks that the text colors meet WCAG AA (4.5:1) in both themes.

### Backend errors

If a request gets no response, a red panel shows above the page. The panel shows the backend URL and the command that starts the backend. Click **Retry** to check the backend again. When the backend answers, the panel closes and the current page loads its data again.

## Test

Start the backend on port 8001 before you run the e2e tests. Run each command from `client/`.

| Command | What it does |
| --- | --- |
| `npm run test:rust` | Runs `cargo test` in `src-tauri`. Builds the app on the Tauri mock runtime, and checks the config, the CSP, and that the MCP bridge is opt-in. |
| `npm run test:e2e` | Runs Playwright against a Vite server on port 1430. Forces desktop mode and runs once with a light OS theme and once with a dark OS theme. |
| `npm run verify` | Runs `vite build`, then the Rust tests, then the e2e tests. |

The e2e tests in `client/e2e/desktop.spec.js` check these items:

- Every nav tab loads with no error.
- The theme choice survives a reload, and **System** follows the OS.
- The backend-down panel and **Retry** work.
- The theme colors meet WCAG AA contrast.

Locally, the tests use the installed Google Chrome. In CI (`CI=1`), run `npx playwright install chromium` first.

## Drive the app with the MCP bridge

An AI agent can drive the real desktop app through the Tauri MCP bridge. The agent can take screenshots, read the DOM, click, and run JavaScript. The setup is the same as in the motion project.

- Cargo feature `mcp-bridge` adds `tauri-plugin-mcp-bridge` 0.12. Release builds do not include it.
- `client/src-tauri/tauri.mcp.conf.json` turns on `withGlobalTauri`.
- `client/src-tauri/mcp-bridge.capability.json` grants `mcp-bridge:default`. `lib.rs` adds this capability at run time. Do not move it into `capabilities/`. `tauri-build` checks that folder against the compiled plugins, so the build fails when the feature is off.
- The bridge listens on `127.0.0.1` only, on the first free port from 9223.

To use the bridge:

1. Add the `tauri` server to `.mcp.json` in the repository root:

   ```json
   "tauri": {
     "type": "stdio",
     "command": "npx",
     "args": ["-y", "@hypothesi/tauri-mcp-server@0.12.0"],
     "env": {}
   }
   ```

2. Restart Claude Code, so that it loads the `mcp__tauri__*` tools.
3. Start the backend, then start the app with the bridge:

   ```bash
   cd client
   npm run tauri:mcp
   ```

4. In Claude Code, call `driver_session` with `action: "start"`. Then use `webview_screenshot`, `webview_interact`, and `webview_execute_js`.

Keep the bridge crate and the npm server on the same minor version (0.12). Version 0.13 needs `tauri` 2.12 or later.

Notes from use:

- If another program holds port 9223, the bridge takes the next free port. Pass that port to `driver_session` (for example `port: 9224`).
- Wait about one second after a click before you call `webview_screenshot`. Without the wait, the tool can return the previous frame.
- `webview_screenshot` captures only the web content, not the native window buttons.
- A `location.reload()` removes the bridge helpers from the page. Stop and start the driver session after a reload.

The screenshots in `desktop/screenshots/` come from the real app through this bridge. They show every tab in light mode and dark mode.

## Known limits

- The app does not start or bundle the backend. Start the backend on port 8001 yourself.
- The CSP allows only `http://localhost:8001` and `http://127.0.0.1:8001`. If you set a different `VITE_API_BASE_URL`, add the new origin to `connect-src` too.
- The app is not code-signed or notarized. macOS Gatekeeper warns on the first open of a downloaded copy.
- The app has no native menu other than the Tauri default.
- `client/src-tauri/Cargo.lock` matches the motion lockfile (`tauri` 2.9.5). The root `.gitignore` ignores `*.lock`, so git does not track it.
- These warnings were in the app before this change: `Failed to resolve component: PurchaseOrderModal` on the Overview page, and a 404 from `GET /api/tasks` (the backend has no `/api/tasks` route).
