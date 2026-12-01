import { test, expect, TABS, THEME_KEY } from './fixtures.js'

// These specs call the real FastAPI backend at http://localhost:8001.
// Start it first: cd server && uv run python main.py

test.describe('desktop shell', () => {
  test('runs in desktop mode and follows the OS color scheme by default', async ({ page }, testInfo) => {
    await page.goto('/')
    const html = page.locator('html')
    await expect(html).toHaveClass(/\bdesktop\b/)
    const expected = testInfo.project.use.colorScheme === 'dark' ? 'dark' : 'light'
    await expect(html).toHaveAttribute('data-theme', expected)
    await expect(page.getByTestId('theme-system')).toHaveAttribute('aria-pressed', 'true')
  })

  test('every nav tab loads without an error', async ({ page }) => {
    await page.goto('/')
    for (const tab of TABS) {
      await page.getByTestId(`nav-${tab.id}`).click()
      await expect(page).toHaveURL(new RegExp(`${tab.path === '/' ? '/$' : tab.path}$`))
      await expect(page.getByTestId(`nav-${tab.id}`)).toHaveClass(/active/)
      const main = page.locator('.main-content')
      // Each view shows .loading while it fetches, then its content.
      await expect(main.locator('.loading')).toHaveCount(0, { timeout: 10_000 })
      await expect(main.locator(':scope > * > .error, :scope > .error')).toHaveCount(0)
      await expect(page.getByTestId('backend-error')).toHaveCount(0)
      await expect(main).not.toBeEmpty()
      await expect(main.locator('h2, h3, table, .card').first()).toBeVisible()
    }
  })
})

test.describe('theme toggle', () => {
  for (const mode of ['dark', 'light']) {
    test(`${mode} choice is saved and survives a reload`, async ({ page }) => {
      await page.goto('/')
      await page.getByTestId(`theme-${mode}`).click()
      await expect(page.locator('html')).toHaveAttribute('data-theme', mode)
      expect(await page.evaluate((k) => localStorage.getItem(k), THEME_KEY)).toBe(mode)

      await page.reload()
      await expect(page.locator('html')).toHaveAttribute('data-theme', mode)
      await expect(page.getByTestId(`theme-${mode}`)).toHaveAttribute('aria-pressed', 'true')
      // The body really changes color, not only the attribute.
      const bg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor)
      const [r, g, b] = bg.match(/\d+/g).map(Number)
      const luminance = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
      if (mode === 'dark') expect(luminance).toBeLessThan(0.2)
      else expect(luminance).toBeGreaterThan(0.8)
    })
  }

  test('System returns to the OS setting', async ({ page }, testInfo) => {
    await page.goto('/')
    const os = testInfo.project.use.colorScheme === 'dark' ? 'dark' : 'light'
    const other = os === 'dark' ? 'light' : 'dark'
    await page.getByTestId(`theme-${other}`).click()
    await expect(page.locator('html')).toHaveAttribute('data-theme', other)
    await page.getByTestId('theme-system').click()
    await expect(page.locator('html')).toHaveAttribute('data-theme', os)
    await page.reload()
    await expect(page.locator('html')).toHaveAttribute('data-theme', os)
    expect(await page.evaluate((k) => localStorage.getItem(k), THEME_KEY)).toBe('system')
  })
})

test.describe('backend down', () => {
  test('shows an error with Retry, and Retry recovers', async ({ page }) => {
    // Refuse every backend request, as if the server were stopped.
    const block = (route) => route.abort('connectionrefused')
    await page.route('http://localhost:8001/**', block)
    await page.goto('/inventory')

    const banner = page.getByTestId('backend-error')
    await expect(banner).toBeVisible()
    await expect(banner).toHaveAttribute('role', 'alert')
    await expect(banner).toContainText('localhost:8001')
    const retry = page.getByTestId('backend-retry')
    await expect(retry).toBeVisible()

    // Still down: Retry keeps the banner.
    await retry.click()
    await expect(banner).toBeVisible()

    // Backend back: Retry clears the banner and the view loads its data.
    await page.unroute('http://localhost:8001/**', block)
    await retry.click()
    await expect(banner).toHaveCount(0)
    await expect(page.locator('.main-content table').first()).toBeVisible()
  })
})

test.describe('contrast', () => {
  // WCAG AA: 4.5:1 for body text. Reads the live CSS variables, so a token
  // edit that breaks contrast fails here in either theme.
  test('text tokens meet WCAG AA in light and dark', async ({ page }) => {
    for (const mode of ['light', 'dark']) {
      await page.goto('/')
      await page.getByTestId(`theme-${mode}`).click()
      const failures = await page.evaluate(() => {
        const css = getComputedStyle(document.documentElement)
        const probe = document.createElement('div')
        document.body.appendChild(probe)
        const rgba = (name) => {
          probe.style.color = css.getPropertyValue(name).trim()
          const m = getComputedStyle(probe).color.match(/[\d.]+/g).map(Number)
          return { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 }
        }
        const over = (fg, bg) => ({
          r: fg.r * fg.a + bg.r * (1 - fg.a),
          g: fg.g * fg.a + bg.g * (1 - fg.a),
          b: fg.b * fg.a + bg.b * (1 - fg.a),
          a: 1
        })
        const lum = ({ r, g, b }) => {
          const ch = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4 }
          return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)
        }
        const ratio = (a, b) => {
          const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x)
          return (hi + 0.05) / (lo + 0.05)
        }
        const surface = rgba('--bg-surface')
        // [text, background] pairs the UI actually uses.
        const pairs = [
          ['--text-primary', '--bg-surface'], ['--text-body', '--bg-surface'],
          ['--text-secondary', '--bg-surface'], ['--text-muted', '--bg-surface'],
          ['--text-primary', '--bg-app'], ['--text-muted', '--bg-app'],
          ['--accent', '--bg-surface'], ['--accent', '--accent-soft'],
          ['--success-text', '--success-soft'], ['--warning-text', '--warning-soft'],
          ['--danger-text', '--danger-soft'], ['--danger-text', '--danger-softer'],
          ['--accent-text', '--accent-soft-strong'], ['--info-text', '--info-soft'],
          ['--text-on-accent', '--accent-solid'], ['--text-on-accent', '--danger-solid']
        ]
        const out = []
        for (const [fg, bg] of pairs) {
          const back = over(rgba(bg), surface)
          const r = ratio(over(rgba(fg), back), back)
          if (r < 4.5) out.push(`${fg} on ${bg}: ${r.toFixed(2)}`)
        }
        probe.remove()
        return out
      })
      expect(failures, `${mode} mode`).toEqual([])
    }
  })
})
