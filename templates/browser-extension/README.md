# My App

An extension for Chrome, Edge, Brave and Firefox. The example shows reading times on Wikipedia. You need
Node 24.

```sh
npm install
npm run dev     # opens a browser with the extension in it, and reloads it as you edit
```

`npm run dev:firefox` does the same in Firefox.

Start with the name and description in `wxt.config.ts`, then the page to change in
`src/entrypoints/wikipedia.content.ts`. Replace the icons in `public/icon/`.

To use it every day without publishing it: run `npm run build`, open `chrome://extensions`, turn on Developer
mode, click "Load unpacked" and choose `.output/chrome-mv3`.

## Tests

Run `npx playwright install chromium` once, then `npm run check` for every check.

## Publish

1. Set your own `gecko.id` in `wxt.config.ts`, and raise the version in `package.json`.
2. Run `npm run zip`, which puts a file for each store in `.output/`.
3. Upload them at https://chrome.google.com/webstore/devconsole (one-time fee) and
   https://addons.mozilla.org/developers (free). Firefox also asks for the `-sources` file.

Stores review each version. Every permission you ask for needs a reason, and slows the review down.
