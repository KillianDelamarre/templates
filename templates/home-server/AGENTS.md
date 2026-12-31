# home-server

Docker Compose services for a home server on Debian 13, with scripts to run it. No programming language besides Bash.

- `compose.yaml`: lists the services. `COMPOSE_PROFILES` in `.env` turns them on
- `services/`: one file per service. `gpu/`: changes for each kind of graphics chip
- `proxy/Caddyfile`: the address of each service. `proxy/site/`: the start page
- `setup.sh`: prepares the computer. `start.sh`: starts what's turned on, and does first-time settings
- `backup.sh`, `restore.sh`, `restic.sh`, `health.sh`: backups and alerts
- `host/`: settings and timers that `setup.sh` and `start.sh` copy. `lib.sh` is shared by the scripts
- `.env.example`: every setting. `setup.sh` fills in each `generate`
- `HOME_LAB.md`: the guide for people. Update it when something they do changes
- `test.sh`: setup, start, backup, disaster and restore on a simulated computer

To add a service: a file in `services/` with a profile, a line in `compose.yaml`, an address in the `Caddyfile`, a link in
`proxy/site/index.html`, and a row in `README.md`.

Rules:

- Never run `restore.sh`, or delete anything in `APPS_DIR` or `STORAGE_DIR`, without the user asking for it. Never print `.env`.
- Only the proxy, DNS, VPN, Syncthing and Git over SSH have `ports:`. Each starts with `${SERVER_IP}:`, because Docker ignores
  the firewall and would otherwise listen everywhere.
- Data goes in `APPS_DIR` (programs, databases) or `STORAGE_DIR` (people's files). Named volumes aren't backed up.
- Pin major versions. Read the release notes before raising one, above all for Immich and its database.
- A program that runs as `PUID` needs its folder made in `start.sh`.
- Scripts must be safe to run twice, and say what went wrong in plain words.

Run `./check.sh` after changes, and `./test.sh` after changing a script.
