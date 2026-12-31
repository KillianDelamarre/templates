# My App

You need Node 24, and either Postgres or Docker.

```sh
npm install
npm run setup   # creates .env, the database and its tables
npm run dev
```

No Postgres installed? Run `npm run setup -- --docker` instead, which runs it in Docker.

To use a hosted database such as Neon, run setup once, set `DATABASE_URL` in `.env`, and run it again.

Start by editing `src/config/site.ts` and `src/config/plans.ts`, then replace the example notes
feature in `src/features/notes`.

Accounts work straight away, and emails are printed in the terminal. Payments need a Stripe key.

## Turn on payments

1. Put a Stripe test key in `.env` as `STRIPE_SECRET_KEY`.
2. Run `npm run stripe:setup` to create the plans from `src/config/plans.ts` in Stripe.
3. In Stripe's test mode, save the customer portal settings once: https://dashboard.stripe.com/test/settings/billing/portal
4. Install the Stripe CLI, run `stripe login`, then `npm run stripe:listen` in a second terminal.
   Copy the `whsec_...` value it prints to `STRIPE_WEBHOOK_SECRET` and restart the app.
5. Subscribe with card 4242 4242 4242 4242, any future date and any CVC.

## Turn on email

Verify your domain at https://resend.com, then set `EMAIL_DELIVERY=resend`, `RESEND_API_KEY` and `EMAIL_FROM`.

## Tests

`npx playwright install chromium-headless-shell` once, then `npm test`. Tests use a separate
database whose name ends in `_test`, and a fake Stripe, so they never touch your Stripe account.

## Deploy

The `Dockerfile` works on any host that runs containers. On GitHub, run the Release workflow from the
Actions tab to test the app and publish its image. Give it the variables below when it starts.
To try the whole app in Docker on your computer, run `docker compose --profile app up --build`.

On Vercel or any Node host:

1. Set every variable from `.env.example`, using live keys, a new `BETTER_AUTH_SECRET`
   (`openssl rand -hex 32`) and the site's address as `BETTER_AUTH_URL`.
2. Run `DATABASE_URL=<production url> npm run db:migrate`, now and after each database change.
3. Run `stripe:setup` once with the live key in `.env`, then put the test key back.
4. In Stripe, add a webhook to `https://<your site>/api/auth/stripe/webhook` with the events
   `checkout.session.completed` and `customer.subscription.created`, `.updated` and `.deleted`.
5. Set `IP_HEADER` as described in `.env.example`, or attackers may get around the login limit.
6. Add your own terms and privacy pages before charging anyone.
