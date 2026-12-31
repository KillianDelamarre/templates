# web-fullstack

Next.js app with accounts, email and a Postgres database.

- `src/config/site.ts`: app name, description, navigation
- `src/env.ts`: every environment variable, checked at startup. Also add new ones to `.env.example`
- `src/app/(marketing)`: public pages. `(auth)`: sign-in pages. `(app)`: pages that need an account
- `src/features/<name>/`: one folder per feature, holding its components, `queries.ts` and `actions.ts`
- `src/features/notes/`: example feature. Copy its shape, then delete it
- `src/lib/session.ts`: `requireUser()` and `getUser()`
- `src/lib/auth.ts`: login settings (Better Auth)
- `src/db/schema/`: database tables (Drizzle)
- `src/lib/email.ts`: `sendEmail()`. Prints to the terminal unless `EMAIL_DELIVERY=resend`
- `src/components/ui/`: shadcn/ui; add more with `npx shadcn@latest add <name>`
- `Dockerfile` and `compose.yaml`: for deploying, and for Postgres without installing it. When you add a
  required variable to `src/env.ts`, give it a placeholder in the `Dockerfile` build step too
- `.github/workflows/`: `ci.yml` runs every check on GitHub; `release.yml` publishes the Docker image, by hand

Commands: `npm run setup` (once, `-- --docker` for Postgres in Docker), `npm run dev`, `npm test` (builds, then runs browser tests),
`npm run check` (lint, typecheck, tests).

## Rules

- Every query and server action calls `requireUser()` itself and filters by `user.id`. Page checks
  alone don't protect data.
- Anything that reads the session or the database renders inside `<Suspense>`; the build fails otherwise.
- After a server action changes data, call `refresh()` from `next/cache`.
- Database change: edit `src/db/schema/`, run `npm run db:generate`, then `npm run db:migrate`.
  Commit the files in `drizzle/`, and never edit one that has already been applied.
- `src/db/schema/auth.ts` is generated. After changing plugins in `src/lib/auth.ts`, run
  `node --env-file=.env "$(which npx)" auth@latest generate --config src/lib/auth.ts --output src/db/schema/auth.ts`.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
