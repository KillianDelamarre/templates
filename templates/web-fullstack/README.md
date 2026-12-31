# My App

You need Node 24 and Postgres.

```sh
npm install
npm run setup   # creates .env, the database and its tables
npm run dev
```

To use a hosted database such as Neon, run setup once, set `DATABASE_URL` in `.env`, and run it again.

Start by editing `src/config/site.ts`, then replace the example notes feature in `src/features/notes`.

## Tests

`npx playwright install chromium-headless-shell` once, then `npm test`. Tests use a separate
database whose name ends in `_test`.

## Deploy

On Vercel or any Node host, set `DATABASE_URL`, `BETTER_AUTH_SECRET` (`openssl rand -hex 32`) and
`BETTER_AUTH_URL` (the site's address). Before the first deploy, and after each database change,
run `DATABASE_URL=<production url> npm run db:migrate`.

There is no "forgot password" here, because that needs email. The `saas` template has it.
