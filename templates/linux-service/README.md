# My App

A program that runs in the background on a Linux server or Raspberry Pi. It starts with the computer,
and restarts if it crashes or freezes. You need [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run python -m service --once   # does the work once, also on a Mac
uv run python -m service          # keeps running. Stop with Ctrl+C
```

Replace the example in `service/work.py` with your own work. For a Telegram bot, start from
`examples/telegram_bot.py`, which explains how.

## Install it on Linux

Install uv there, copy the project over (with `git clone`, for example), then run one of these inside it:

```sh
sudo ./install.sh              # runs all the time
sudo ./install.sh --schedule   # runs daily. Change when in deploy/scheduled.timer
```

It needs a system with systemd, such as Ubuntu, Debian, Fedora or Raspberry Pi OS (64-bit). To update,
get the new code and run the same command again. `my-app` below stands for the name in `pyproject.toml`.

To use a Raspberry Pi's pins or sensors, change the line marked in `deploy/always.service` or
`deploy/scheduled.service` first. Access to hardware is blocked otherwise.

| To | Run |
|---|---|
| See its logs | `journalctl -u my-app -f` |
| See if it's running | `systemctl status my-app` |
| Change settings | `sudo nano /etc/my-app.env`, then `sudo systemctl restart my-app` |
| Remove it | `sudo ./uninstall.sh` |

`./check.sh` runs every check. `sudo ./deploy/test.sh` tests a real install, and is meant for a spare
Linux computer. GitHub runs both.
