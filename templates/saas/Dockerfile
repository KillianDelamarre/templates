FROM node:24-slim AS packages
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM packages AS build
COPY . .
RUN mkdir -p public
# The build checks that settings exist but doesn't use them. The real ones are given at startup.
RUN STANDALONE=1 DATABASE_URL=postgres://build/build BETTER_AUTH_URL=http://build \
  BETTER_AUTH_SECRET=only-used-while-building-the-image \
  STRIPE_SECRET_KEY=build STRIPE_WEBHOOK_SECRET=build EMAIL_DELIVERY=log EMAIL_FROM=build \
  npm run build

# Applies database changes: docker build --target migrate
FROM packages AS migrate
COPY drizzle.config.ts tsconfig.json ./
COPY drizzle ./drizzle
CMD ["npx", "drizzle-kit", "migrate"]

FROM node:24-slim AS app
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/public ./public
COPY --from=build --chown=node:node /app/.next/static ./.next/static
USER node
EXPOSE 3000
CMD ["node", "server.js"]
