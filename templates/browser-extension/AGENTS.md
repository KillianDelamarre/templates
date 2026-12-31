# browser-extension

Extension for Chrome and Firefox, built with WXT, React and TypeScript.

- `wxt.config.ts`: name, permissions and the rest of the manifest
- `src/entrypoints/`: each file here becomes a part of the extension
  - `wikipedia.content.ts`: runs inside pages. An example, meant to be replaced
  - `popup/`: opens from the toolbar icon
  - add `background.ts` for work without a page, such as alarms and shortcuts
- `src/lib/settings.ts`: saved settings, shared by every part
- `src/lib/`: logic without browser features, with unit tests next to it
- `e2e/`: loads the built extension into a real browser
- `.github/workflows/`: `ci.yml` runs every check on GitHub

`browser`, `defineContentScript` and similar are imported automatically by WXT.

Rules:

- Ask for the fewest permissions and sites that work. Adding one later turns the extension off until each
  user accepts it.
- Pages are untrusted: use `textContent`, never `innerHTML`, for anything that comes from one.
- Everything in an extension can be read by its users, so never put API keys in it.
- All code must be in the package. Stores refuse extensions that load scripts from elsewhere.
- A background script is stopped after about 30 seconds without work. Keep state in `storage`, not in variables.
- Sites change their pages, so check that an element exists before using it.

Run `npm run check` after changes.
