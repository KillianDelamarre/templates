// One-time local setup: creates .env, the database and its tables. Safe to re-run.
import { execFileSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import pg from "pg";

if (!existsSync(".env")) {
  const appName = JSON.parse(readFileSync("package.json", "utf8")).name;
  const env = readFileSync(".env.example", "utf8")
    .replace("__APP_NAME__", appName.replace(/[^a-z0-9]+/gi, "_").toLowerCase())
    .replace("BETTER_AUTH_SECRET=", `BETTER_AUTH_SECRET=${randomBytes(32).toString("hex")}`);
  writeFileSync(".env", env);
  console.log("Created .env");
}
process.loadEnvFile(".env");

const url = new URL(process.env.DATABASE_URL);
const name = decodeURIComponent(url.pathname.slice(1));

// Hosted databases already exist, so only create local ones.
if (["localhost", "127.0.0.1"].includes(url.hostname)) {
  const adminUrl = new URL(url);
  adminUrl.pathname = "/postgres";
  const client = new pg.Client({ connectionString: adminUrl.href });
  try {
    await client.connect();
  } catch (error) {
    console.error(`Can't reach Postgres at ${url.host}. Start it, or set DATABASE_URL in .env.`);
    console.error(error.message);
    process.exit(1);
  }
  const { rowCount } = await client.query("select 1 from pg_database where datname = $1", [name]);
  if (!rowCount) {
    await client.query(`create database ${client.escapeIdentifier(name)}`);
    console.log(`Created database ${name}`);
  }
  await client.end();
}

execFileSync("npx", ["drizzle-kit", "migrate"], { stdio: "inherit" });
console.log("Ready. Run: npm run dev");
