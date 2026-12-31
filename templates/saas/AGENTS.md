# saas

Next.js app with accounts, Postgres, Stripe subscriptions and email.

- `src/config/site.ts`: app name, description, navigation
- `src/env.ts`: every environment variable, checked at startup. Also add new ones to `.env.example`
- `src/app/(marketing)`: public pages. `(auth)`: sign-in pages. `(app)`: pages that need an account
- `src/features/<name>/`: one folder per feature, holding its components, `queries.ts` and `actions.ts`
- `src/features/notes/`: example feature. Copy its shape, then delete it
- `src/lib/session.ts`: `requireUser()` and `getUser()`
- `src/lib/auth.ts`: login settings (Better Auth)
- `src/db/schema/`: database tables (Drizzle)
- `src/components/ui/`: shadcn/ui; add more with `npx shadcn@latest add <name>`
- `src/config/plans.ts`: plans, prices and limits, used by the pricing page, billing page and limit checks
- `src/features/billing/queries.ts`: `getPlan()` returns the user's current plan and limits
- `src/lib/email.ts`: `sendEmail()`. Prints to the terminal unless `EMAIL_DELIVERY=resend`
- `e2e/fake-stripe.mjs`: stands in for Stripe in tests. Extend it if the app calls new Stripe endpoints
- `Dockerfile` and `compose.yaml`: for deploying, and for Postgres without installing it. When you add a
  required variable to `src/env.ts`, give it a placeholder in the `Dockerfile` build step too
- `.github/workflows/`: `ci.yml` runs every check on GitHub; `release.yml` publishes the Docker image, by hand

Commands: `npm run setup` (once, `-- --docker` for Postgres in Docker), `npm run dev`, `npm test` (builds, then runs browser tests),
`npm run check` (lint, typecheck, tests).

## Rules

- Next.js changes a lot between versions, so what you remember may be wrong. Before using one of its features,
  search for it in `node_modules/next/dist/docs/` and read that page.
- Every query and server action calls `requireUser()` itself and filters by `user.id`. Page checks
  alone don't protect data.
- Anything that reads the session or the database renders inside `<Suspense>`; the build fails otherwise.
- After a server action changes data, call `refresh()` from `next/cache`.
- Database change: edit `src/db/schema/`, run `npm run db:generate`, then `npm run db:migrate`.
  Commit the files in `drizzle/`, and never edit one that has already been applied.
- `src/db/schema/auth.ts` is generated. After changing plugins in `src/lib/auth.ts`, run
  `node --env-file=.env "$(which npx)" auth@latest generate --config src/lib/auth.ts --output src/db/schema/auth.ts`.

## Billing rules

- Check limits on the server with `getPlan()`, as `createNote` does. Hiding a button is not a limit.
- The Stripe webhook is the source of truth for subscriptions, at `/api/auth/stripe/webhook`.
- Don't change the price of a live plan in `plans.ts`: subscribers are matched by lookup key. Add a new plan.
- Deleting an account deletes its Stripe customer first (`delete-billing-data.ts`). Keep that, or
  deleted users keep being charged.
- Users can sign in before confirming their email. To require it, set
  `emailAndPassword.requireEmailVerification` in `src/lib/auth.ts`.
