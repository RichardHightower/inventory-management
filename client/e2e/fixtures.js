import { test as base, expect } from '@playwright/test'

// Every tab in the nav bar, in order. `path` is the vue-router route.
export const TABS = [
  { id: 'overview', path: '/' },
  { id: 'inventory', path: '/inventory' },
  { id: 'orders', path: '/orders' },
  { id: 'finance', path: '/spending' },
  { id: 'demand', path: '/demand' },
  { id: 'restocking', path: '/restocking' },
  { id: 'reports', path: '/reports' }
]

export const THEME_KEY = 'catalyst-theme'

// Forces desktop mode: main.js adds html.desktop when this global exists,
// which is what the Tauri 2 webview provides. Nothing else reads it.
export const test = base.extend({
  page: async ({ page }, use) => {
    await page.addInitScript(() => {
      window.__TAURI_INTERNALS__ = window.__TAURI_INTERNALS__ || {}
    })
    await use(page)
  }
})

export { expect }
