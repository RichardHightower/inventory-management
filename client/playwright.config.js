import { defineConfig, devices } from '@playwright/test'

// E2E for the desktop UI, run against the Vite dev server in a browser.
// e2e/fixtures.js forces desktop mode (the same __TAURI_INTERNALS__ check the
// real webview passes), and the two projects emulate the OS color scheme so
// "System" mode is tested in both light and dark.
//
// Port 1430: 3000 is the web frontend and 1420 is `tauri dev`. Never reuse a
// running server, so a run never tests someone else's build.
const PORT = 1430

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: [['list']],
  use: {
    baseURL: `http://localhost:${PORT}`,
    viewport: { width: 1360, height: 860 },
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure'
  },
  projects: [
    {
      name: 'desktop-light',
      use: {
        ...devices['Desktop Chrome'],
        viewport: { width: 1360, height: 860 },
        colorScheme: 'light',
        // Locally drive the installed Google Chrome (no browser download).
        // CI installs Playwright's pinned Chromium instead.
        ...(process.env.CI ? {} : { channel: 'chrome' })
      }
    },
    {
      name: 'desktop-dark',
      use: {
        ...devices['Desktop Chrome'],
        viewport: { width: 1360, height: 860 },
        colorScheme: 'dark',
        ...(process.env.CI ? {} : { channel: 'chrome' })
      }
    }
  ],
  webServer: {
    command: `npx vite --port ${PORT} --strictPort`,
    url: `http://localhost:${PORT}`,
    reuseExistingServer: false,
    timeout: 120_000
  }
})
