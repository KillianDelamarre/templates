# web-basic

React and Vite app that runs entirely in the browser. No server, no accounts.

- `src/config/site.ts`: app name, description, navigation
- `src/App.tsx`: routes
- `src/pages/`: one file per page
- `src/components/`: shared components. `ui/` is shadcn/ui; add more with `npx shadcn@latest add <name>`
- `src/hooks/use-local-storage.ts`: state that survives reloads
- `src/index.css`: colors and theme, light and dark
- `src/components/checklist-demo.tsx`: example feature, meant to be replaced (update `src/App.test.tsx` too)
- `.github/workflows/`: `ci.yml` runs every check on GitHub

Commands: `npm run dev`, `npm test`, `npm run check` (lint, tests, typecheck, build).

Anything in this app is visible to visitors, so never put API keys here. If the app needs secrets,
accounts or shared data, start from `web-fullstack` instead.
