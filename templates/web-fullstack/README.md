# My App

You need Node 24, and either Postgres or Docker.

```sh
npm install
npm run setup   # creates .env, the database and its tables
npm run dev
```

No Postgres installed? Run `npm run setup -- --docker` instead, which runs it in Docker.

To use a hosted database such as Neon, run setup once, set `DATABASE_URL` in `.env`, and run it again.

Start by editing `src/config/site.ts`, then replace the example notes feature in `src/features/notes`.

Emails are printed in the terminal. To send them, verify your domain at https://resend.com, then set
`EMAIL_DELIVERY=resend`, `RESEND_API_KEY` and `EMAIL_FROM`. Password resets need this once you're online.

## Tests

`npx playwright install chromium-headless-shell` once, then `npm test`. Tests use a separate
database whose name ends in `_test`.

## Deploy

The `Dockerfile` works on any host that runs containers. On GitHub, run the Release workflow from the
Actions tab to test the app and publish its image. Give it the variables below when it starts.
To try the whole app in Docker on your computer, run `docker compose --profile app up --build`.

On Vercel or any Node host, set `DATABASE_URL`, `BETTER_AUTH_SECRET` (`openssl rand -hex 32`),
`BETTER_AUTH_URL` (the site's address) and the email settings above. Before the first deploy, and after each database change,
run `DATABASE_URL=<production url> npm run db:migrate`.

Also set `IP_HEADER` as described in `.env.example`, or attackers may get around the login limit.
