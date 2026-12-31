import { readingMinutes } from '@/lib/reading-time'
import { enabled } from '@/lib/settings'

/** Runs inside matching pages. It can read and change them, but not their JavaScript. */
export default defineContentScript({
  matches: ['https://*.wikipedia.org/wiki/*'],
  async main(ctx) {
    const title = document.querySelector('#firstHeading')
    const article = document.querySelector<HTMLElement>('#mw-content-text')
    if (!title || !article) return

    const label = document.createElement('p')
    label.dataset.readingTime = ''
    label.textContent = `${readingMinutes(article.innerText)} min read`

    const show = (on: boolean) => (on ? title.after(label) : label.remove())
    show(await enabled.getValue())
    // Follows the switch in the popup, without reloading the page.
    ctx.onInvalidated(enabled.watch(show))
  },
})
