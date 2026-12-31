# Connect the pieces

Each template works alone. These are the usual ways to combine them.

## A React page that uses your API

Start `web-basic` and `api` as two projects. In `web-basic`, add this to `vite.config.ts`, so that `/api` leads to your API while you
develop:

```ts
server: {
  proxy: {
    '/api': { target: 'http://localhost:8000', rewrite: (path) => path.replace(/^\/api/, '') },
  },
},
```

Then call it from the page:

```ts
const response = await fetch('/api/items', { headers: { Authorization: `Bearer ${token}` } })
if (!response.ok) throw new Error(`The API answered ${response.status}`)
const items = await response.json()
```

`token` comes from `POST /api/auth/sign-in`. Online, serve both from the same address, so nothing else changes. With Caddy:

```
app.example.com {
	handle_path /api/* {
		reverse_proxy api:8000
	}
	handle {
		root * /srv/site
		try_files {path} /index.html
		file_server
	}
}
```

`/srv/site` holds what `npm run build` puts in `dist/`. In the API's settings, set `FORWARDED_ALLOW_IPS` to Caddy's address.

If the app is mostly pages and accounts, `web-fullstack` does both in one project.

## A pipeline that feeds a dashboard

`data-pipeline` writes its results to `data/exports/` as Parquet files, and `data-analysis` turns every file in its data folder into a
table. Point one at the other:

```sh
DATA_DIR=/path/to/pipeline/data/exports uv run streamlit run dashboard.py
```

Then change the SQL in `analysis/metrics.py` to use your tables.

## A trained model behind an API

1. Copy the `ml/` folder and your `models/` folder into the `api` project, and add its packages with `uv add`.
2. Load the model once when the program starts, with `load()` from `ml/store.py`.
3. In a route, turn the request into a one-row table and pass it to `predict()` from `ml/predict.py`.
4. Add `COPY ml ./ml` and `COPY models ./models` to the `Dockerfile`.

## Something that runs every night

- **A script or pipeline on a server:** put it in `linux-service` and install it with `--schedule`.
- **Slow work that a user starts:** use the background jobs in `api`.

## An app on your own server

- **At home:** "Add your own app" in [home-server](../templates/home-server/README.md) shows how.
- **Rented:** publish the image with the project's Release workflow, then use [infrastructure](../templates/infrastructure/README.md).

## Code shared by several projects

Put it in a `python-library`, then add it to each project with `uv add --editable ../my-library`.
