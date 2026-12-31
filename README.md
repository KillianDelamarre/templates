# Project templates

One place for the code I'd otherwise write again for every new idea: whole projects to start from, small tools, single files
to copy, and guides.

- **Start from something that works.** Logins, databases, tests and deployment are already there, so you can go straight to
  what's unique to your idea.
- **Depend on fewer companies.** Nothing here needs AI to run. When AI helps, it can be a model on your own computer, and there's a
  guide to running your own server at home.
- **Take what you want.** It's open to everyone. Each template works alone, so copy one and ignore the rest.

> **This is a starting point, not a finished product.** Expect to debug, fix and change things to fit your project. Much of it has
> tests, but not everything has been tried on real hardware, with real services or on every system, and packages go out of
> date. Before other people rely on something you build from it, go through [Before launch](docs/before-launch.md).

## Start here

| | |
|---|---|
| **[I need to…](docs/find.md)** | Find the right file for a job, from resetting passwords to scraping a website |
| [Templates](#templates) | Whole projects to start from |
| [Scripts](scripts/README.md) | Tools that run as they are, mostly for data files |
| [Recipes](recipes/README.md) | Single files to copy into a project: uploads, webhooks, PDFs, local AI |
| [Connect the pieces](docs/connect.md) | A React page with your API, a pipeline with a dashboard |
| [Commands](docs/cheatsheet.md) | Git, Docker, Postgres, SQL and Linux |
| [Before launch](docs/before-launch.md) | What to check before real people use it |
| [Local AI](docs/local-ai.md) | Have a model on your own computer help you write code |
| [Home server](templates/home-server/HOME_LAB.md) | Your own films, photos, passwords, code and AI at home |

## Templates

**Backend and data** (Python)

| Template | Stack | Use it for |
|---|---|---|
| [`api`](templates/api) | FastAPI, Postgres, accounts, API keys, background jobs, live updates | Backends and services |
| [`data-pipeline`](templates/data-pipeline) | dbt, DuckDB, Polars | Collecting data from files, APIs and web pages, then cleaning and testing it |
| [`data-analysis`](templates/data-analysis) | DuckDB, marimo, Streamlit | Exploring data and building dashboards |
| [`ml-project`](templates/ml-project) | scikit-learn, Polars | Training, checking and using prediction models |
| [`deep-learning`](templates/deep-learning) | PyTorch | Teaching a model to recognize images |
| [`cli-tool`](templates/cli-tool) | Typer | Command-line tools with commands and options |
| [`python-library`](templates/python-library) | uv, PyPI | Code you want to share between projects |

**Systems and devices**

| Template | Stack | Use it for |
|---|---|---|
| [`linux-service`](templates/linux-service) | Python, systemd | Programs that run in the background on a server or Raspberry Pi, always or on a schedule. Includes a chat bot |
| [`systems-tool`](templates/systems-tool) | Rust | Fast command-line programs that ship as a single file |
| [`embedded`](templates/embedded) | C++, ESP32, PlatformIO | Sensors, gadgets and other devices |
| [`home-server`](templates/home-server) | Docker, Debian | Films, photos, files, passwords, code, AI and backups on your own computer at home |
| [`infrastructure`](templates/infrastructure) | OpenTofu, Hetzner, Docker | A rented server for your app, with HTTPS, a database and backups |

**Web, browser and desktop** (TypeScript)

| Template | Stack | Use it for |
|---|---|---|
| [`web-basic`](templates/web-basic) | React, Vite | Small tools and prototypes: no accounts, no server |
| [`web-fullstack`](templates/web-fullstack) | Next.js, Postgres, login, password reset | Apps with accounts and saved data |
| [`saas`](templates/saas) | `web-fullstack` plus Stripe subscriptions | Anything you want to charge for |
| [`browser-extension`](templates/browser-extension) | React, WXT | Adding to websites, in Chrome, Edge and Firefox |
| [`desktop-app`](templates/desktop-app) | React, Rust, Tauri | Apps for Mac, Windows and Linux |

## Start a project

```sh
./new-project.sh api my-idea
```

This creates `../my-idea` with its own git repository. Open it and follow its README.

What each one needs on your computer. Everything else downloads by itself.

| Templates | Install first |
|---|---|
| Python ones and `embedded` | [uv](https://docs.astral.sh/uv/) (`brew install uv`), which also installs the right Python |
| Web, browser and desktop ones | Node 24 |
| `systems-tool`, `desktop-app` | [Rust](https://rustup.rs) |
| `api`, `web-fullstack`, `saas` | Postgres or Docker as well |
| `embedded`, `systems-tool`, `desktop-app` | A C compiler as well (on a Mac: `xcode-select --install`) |
| `home-server` | A computer with Debian 13 to run it on. Docker, only to test changes |
| `infrastructure` | [OpenTofu](https://opentofu.org) (`brew install opentofu`) and a Hetzner account, which costs money |

## Scripts

[`scripts/`](scripts/README.md) has ready-to-use tools: convert, describe, compare and query data
files, move data in and out of Postgres, download from APIs, and tidy up files.

```sh
uv run scripts/profile_data.py orders.csv
```

## License

[MIT](LICENSE): use it for anything. Projects made from a template don't include the license file.
