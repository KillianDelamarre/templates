# linux-service

Python program that systemd keeps running on Linux.

- `service/work.py`: what it does each time. An example, meant to be replaced
- `examples/telegram_bot.py`: a chat bot to use as `service/work.py`. Delete `examples/` and its test if unused
- `service/__main__.py`: the loop, stopping cleanly, and `--once`
- `service/config.py`: settings. Also add new ones to `settings.env.example`
- `service/systemd.py`: tells systemd that it's ready and not frozen
- `install.sh`, `uninstall.sh`: put it in `/opt/<name>`, with settings in `/etc/<name>.env`
- `deploy/`: systemd files. `always.service` runs all the time, `scheduled.*` at set times.
  `test.sh` tests a real install on Linux
- `.github/workflows/`: `ci.yml` runs every check on GitHub, including the real install

Rules:

- `work()` must finish within `WatchdogSec` in `deploy/always.service`, or systemd restarts it. Give
  every network call a timeout.
- It can be killed at any moment, so running `work()` twice must be safe.
- Save files only in the folder named by `STATE_DIRECTORY`. Everything else is read-only on the server,
  and home folders can't be read.
- Log with `logging`, never to a file: systemd collects and rotates the logs. Never log secrets.
- Installed copies keep their own settings file, so give every new setting a default.

Run `./check.sh` after changes. After changing the scripts or `deploy/`, also run
`sudo ./deploy/test.sh` on a spare Linux computer.
