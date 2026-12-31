import { createHash } from 'node:crypto'
import { resolve } from 'node:path'
import { chromium, expect, test } from '@playwright/test'

const extension = resolve('.output/chrome-mv3')
// Chrome makes the id of an unpacked extension from its folder.
const id = createHash('sha256')
  .update(extension)
  .digest('hex')
  .slice(0, 32)
  .replace(/./g, (digit) => String.fromCharCode(97 + parseInt(digit, 16)))

test('the popup switches the reading time on open pages', async () => {
  const context = await chromium.launchPersistentContext('', {
    channel: 'chromium',
    args: [`--disable-extensions-except=${extension}`, `--load-extension=${extension}`],
  })
  // Stands in for Wikipedia, so the test works offline and never changes.
  await context.route('https://en.wikipedia.org/**', (route) =>
    route.fulfill({
      contentType: 'text/html',
      body: `<h1 id="firstHeading">Tea</h1><div id="mw-content-text">${'word '.repeat(460)}</div>`,
    }),
  )
  const page = await context.newPage()
  await page.goto('https://en.wikipedia.org/wiki/Tea')
  await expect(page.getByText('2 min read')).toBeVisible()

  const popup = await context.newPage()
  await popup.goto(`chrome-extension://${id}/popup.html`)
  const option = popup.getByLabel('Show reading time on Wikipedia')
  await expect(option).toBeChecked()
  await option.uncheck()
  await expect(page.getByText('min read')).toHaveCount(0)
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Tea' })).toBeVisible()
  await expect(page.getByText('min read')).toHaveCount(0)
  await option.check()
  await expect(page.getByText('2 min read')).toBeVisible()
  await context.close()
})
