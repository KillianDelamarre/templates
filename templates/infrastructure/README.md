# My App

Sets up one server that runs your app, with HTTPS, a database and daily backups. It suits the Docker images
published by the `api`, `web-fullstack` and `saas` templates, and most others.

You need [OpenTofu](https://opentofu.org) (`brew install opentofu`), a [Hetzner Cloud](https://console.hetzner.cloud)
account, a domain, and an SSH key (`ssh-keygen -t ed25519` makes one).

**This costs money for as long as the server exists**, even when it's off. Hetzner shows prices per server type.

## Set it up

1. In Hetzner, create a project, then an API token that can read and write (Security > API tokens).
2. Create the server. Read the plan it shows before saying yes:

   ```sh
   cp terraform.tfvars.example terraform.tfvars    # then edit it
   export HCLOUD_TOKEN=...
   tofu init
   tofu apply
   ```

3. Point your domain's A record at the address it prints.
4. Copy `app/.env.example` to `app/.env` and fill it in. For `web-fullstack` and `saas`, also follow the notes in
   `app/compose.yaml`, and add the settings from that template's own `.env.example`, with
   `IP_HEADER=x-forwarded-for`.
5. Run `./deploy.sh`. The certificate can take a minute the first time.

If your image is private, first run this once with a GitHub token that can read packages:
`ssh -t root@ADDRESS docker login ghcr.io -u YOU`

## Every day

| To | Run |
|---|---|
| Put a new version online | `./deploy.sh` (the app is down for a few seconds) |
| Go back to an older one | Set `TAG` in `app/.env` to its commit, then `./deploy.sh`. Database changes aren't undone |
| Save a copy of the database | `./backup.sh` |
| Restore one | `ssh root@ADDRESS 'cd /opt/app && docker compose exec -T db pg_restore -U postgres --clean --if-exists --single-transaction -d postgres' < backups/FILE.dump` |
| See the logs | `ssh root@ADDRESS 'cd /opt/app && docker compose logs -f app'` |

`terraform.tfstate` records what exists. Keep it: without it, OpenTofu doesn't know about your server. It isn't in
git, so back it up. `app/.env` holds your passwords and isn't in git either.

## Delete everything

The server is protected, because the database is on it. Save a backup, then in `main.tf` remove `prevent_destroy`
and set both protections to `false`. Run `tofu apply`, then `tofu destroy`.
