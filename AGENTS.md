# Project templates

Each folder in `templates/` is a complete, standalone project. They share no code: a fix in one
does not reach the others, so check whether it applies to them too. `saas` began as a copy of
`web-fullstack`.

- To start a new project, run `./new-project.sh <template> <name>`. Don't build it inside this repo.
- README.md lists what each template is for. Pick the simplest one that fits.
- Before editing a template, read its `AGENTS.md`.
- After editing one, run its checks: `npm run check` if it has a `package.json`, otherwise `./check.sh`.
- `scripts/` holds tools that run as they are. `files.py` reads and writes data files for them. Test them
  with `uv run scripts/test_scripts.py`.
- `recipes/` holds single files to copy into a project. `docs/` holds the guides. `docs/find.md` lists where
  everything is: add a line there when you add something.
- `.github/workflows/ci.yml` checks the templates that changed. Each template also has its own
  workflows, which only run in projects made from it.

Rules:

- Everything must work without AI. If a project needs AI, it uses a model on the user's own computer.
- `AGENTS.md` is the only guide for coding tools. Don't add files for one company's tool.
- Keep each `AGENTS.md` under 500 words and current: where things are, commands, and rules the code can't
  show. Local models can't read much at once.
- Keep templates generic, files under 200 lines, and the output of checks short.
