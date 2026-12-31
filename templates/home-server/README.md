# My App

Your own server at home: films, photos, files, passwords, code, local AI, ad blocking and a VPN, with backups and alerts.
Everything is free, and nothing is open to the internet except the VPN.

**New to this? Follow [HOME_LAB.md](HOME_LAB.md)**, which starts with choosing the hardware.

On a computer with Debian 13:

```sh
sudo ./setup.sh      # once
sudo nano .env       # choose what to run in COMPOSE_PROFILES
sudo ./start.sh      # then open http://home.arpa
```

| `COMPOSE_PROFILES` | Address | Program |
|---|---|---|
| `media` | movies.home.arpa | [Jellyfin](https://jellyfin.org) |
| `photos` | photos.home.arpa | [Immich](https://immich.app) |
| `files` | files.home.arpa | [Syncthing](https://syncthing.net) |
| `passwords` | passwords.home.arpa | [Vaultwarden](https://github.com/dani-garcia/vaultwarden) |
| `code`, `code-checks` | code.home.arpa | [Forgejo](https://forgejo.org) |
| `ai`, `models` | ai.home.arpa, ollama.home.arpa | [Open WebUI](https://openwebui.com), [Ollama](https://ollama.com) |
| `dns` | dns.home.arpa | [AdGuard Home](https://github.com/AdguardTeam/AdGuardHome) |
| `vpn` | vpn.home.arpa | [wg-easy](https://github.com/wg-easy/wg-easy) (WireGuard) |

## Every day

| To | Run |
|---|---|
| Apply a change to `.env` or a service | `sudo ./start.sh` |
| Get new versions | `sudo ./backup.sh`, then `sudo ./start.sh --update` |
| Back up now | `sudo ./backup.sh` |
| See the backups | `sudo ./restic.sh snapshots` |
| Restore everything | `sudo ./restore.sh` |
| Check for problems | `sudo ./health.sh` |
| See a program's messages | `sudo docker compose logs -f jellyfin` |

## Add your own app

1. Make `services/my-app.yaml`, for example for a project from the `api` template copied to `/srv/projects/my-app`:

   ```yaml
   services:
     my-app:
       build: /srv/projects/my-app
       profiles: [my-app]
       restart: unless-stopped
       env_file: /srv/projects/my-app/.env
   ```

2. Add the file to `compose.yaml`, an address to `proxy/Caddyfile`, and its name to `COMPOSE_PROFILES`.
3. Keep its data in `${APPS_DIR}/my-app`, so it's backed up.

`./check.sh` checks the files. `./test.sh` tries everything on a simulated computer, and needs Docker.
