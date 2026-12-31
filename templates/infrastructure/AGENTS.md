# infrastructure

OpenTofu creates one Hetzner server, and Docker Compose runs the app on it.

- `main.tf`: the server, its firewall and SSH key. `variables.tf`: its settings, set in `terraform.tfvars`
- `server/setup.yaml`: installs Docker when the server is created. Later changes don't reach existing servers
- `app/`: what runs on the server. `compose.yaml` for the services, `Caddyfile` for HTTPS, `.env` for settings
- `deploy.sh`: copies `app/` to the server and runs `app/start.sh` there, which checks that the app stays up. `backup.sh`: downloads the database
- `tests/`: check the plan without an account
- `.github/workflows/`: `ci.yml` runs every check on GitHub. Nothing is created from there

Rules:

- Never run `tofu apply`, `tofu destroy` or `deploy.sh` without the user asking for it: they cost money or
  change what's live. `tofu plan` is safe.
- If a plan says the server "must be replaced" or "will be destroyed", stop: the database is on it.
- Never print or commit `HCLOUD_TOKEN`, `app/.env` or `terraform.tfstate`.
- Only Caddy opens ports. Docker ignores Ubuntu's own firewall, so a `ports:` line on another service can
  put it on the internet.
- When the server gets too small, first raise `server_type`: it keeps the disk, with a short stop.

Run `./check.sh` after changes.
