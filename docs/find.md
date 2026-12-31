# I need to…

Find what you need, then open the file and copy it, or start from its template. To start a project:
`./new-project.sh <template> <name>`.

## Work with data

| I need to… | Look at |
|---|---|
| Convert between CSV, Excel, JSON and Parquet | [convert.py](../scripts/convert.py) |
| See what's in a data file | [profile_data.py](../scripts/profile_data.py) |
| Compare two versions of a file | [compare.py](../scripts/compare.py) |
| Run SQL on a file, without a database | [sql.py](../scripts/sql.py) |
| Move data in or out of Postgres | [postgres.py](../scripts/postgres.py) |
| Collect data every day, then clean and test it | [data-pipeline](../templates/data-pipeline) |
| Load only what's new, without duplicates | [load.py](../templates/data-pipeline/pipeline/load.py) |
| Make a dashboard | [dashboard.py](../templates/data-analysis/dashboard.py), [charts.py](../templates/data-analysis/analysis/charts.py) |
| Explore data in a notebook | [explore.py](../templates/data-analysis/notebooks/explore.py) |
| Get text and tables out of a PDF | [pdf_to_text.py](../recipes/pdf_to_text.py) |

## Get things from the internet

| I need to… | Look at |
|---|---|
| Download everything from an API | [fetch_api.py](../scripts/fetch_api.py) |
| Retry when a site is busy or the connection drops | [http.py](../templates/data-pipeline/pipeline/http.py) |
| Read a website that has no API | [scrape.py](../templates/data-pipeline/pipeline/scrape.py) |
| Receive messages from GitHub and other services | [webhooks.py](../recipes/webhooks.py) |

## Predict and use AI

| I need to… | Look at |
|---|---|
| Predict yes or no from a table | [ml-project](../templates/ml-project) |
| Sort images into groups | [deep-learning](../templates/deep-learning) |
| Ask a local AI model something from code | [ask_model.py](../recipes/ask_model.py) |
| Ask questions about my own documents | [search_documents.py](../recipes/search_documents.py) |
| Have a local model help me write code | [local-ai.md](local-ai.md) |

## Build a backend

| I need to… | Look at |
|---|---|
| Make an API | [api](../templates/api), and [items.py](../templates/api/app/items.py) as an example to copy |
| Sign up, sign in, reset a password | [accounts.py](../templates/api/app/accounts.py), [security.py](../templates/api/app/security.py) |
| Make some things only for admins | [auth.py](../templates/api/app/auth.py), [admin.py](../templates/api/app/admin.py) |
| Give programs an API key | [api_keys.py](../templates/api/app/api_keys.py) |
| Limit how often something can be used | [rate_limit.py](../templates/api/app/rate_limit.py) |
| Do slow work in the background | [jobs.py](../templates/api/app/jobs.py), [worker.py](../templates/api/app/worker.py) |
| Update an open page without a refresh | [events.py](../templates/api/app/events.py) |
| Send email | [email.py](../templates/api/app/email.py) |
| Accept file uploads | [uploads.py](../recipes/uploads.py) |
| Change a database table safely | The "Rules" in [api/AGENTS.md](../templates/api/AGENTS.md) |

## Build something people see

| I need to… | Look at |
|---|---|
| Make a small web tool, without accounts | [web-basic](../templates/web-basic) |
| Make a web app with accounts | [web-fullstack](../templates/web-fullstack) |
| Charge for it | [saas](../templates/saas), and [stripe.ts](../templates/saas/src/lib/stripe.ts) |
| Add something to websites I visit | [browser-extension](../templates/browser-extension) |
| Make an app for Mac, Windows or Linux | [desktop-app](../templates/desktop-app) |
| Make a command-line tool | [cli-tool](../templates/cli-tool) in Python, [systems-tool](../templates/systems-tool) in Rust |
| Make a chat bot | [telegram_bot.py](../templates/linux-service/examples/telegram_bot.py) |

## Run and share it

| I need to… | Look at |
|---|---|
| Run something all the time, or every night | [linux-service](../templates/linux-service) |
| Put an app in Docker | The `Dockerfile` in [api](../templates/api/Dockerfile) or [web-fullstack](../templates/web-fullstack/Dockerfile) |
| Rent a server for my app | [infrastructure](../templates/infrastructure) |
| Run my own server at home | [HOME_LAB.md](../templates/home-server/HOME_LAB.md) |
| Back up a server, and restore it | [backup.sh](../templates/home-server/backup.sh), [restore.sh](../templates/home-server/restore.sh) |
| Get an alert when something breaks | [health.sh](../templates/home-server/health.sh) |
| Check my code on GitHub automatically | [ci.yml](../templates/api/.github/workflows/ci.yml) |
| Use the same code in several projects | [python-library](../templates/python-library) |
| Program an ESP32 board | [embedded](../templates/embedded) |

## Tidy up

| I need to… | Look at |
|---|---|
| Find duplicate files | [find_duplicates.py](../scripts/find_duplicates.py) |
| Rename many files | [rename.py](../scripts/rename.py) |

Combining several of these? See [connect.md](connect.md). About to put it online? See [before-launch.md](before-launch.md).
