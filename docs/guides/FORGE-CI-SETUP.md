# Setting up the full test run on Forge

For the program owner. The full suite runs from timers on Forge instead of GitHub Actions
(ADR-049). It clones `main` fresh each time and never runs a pull request.

## Before you install

The browser suite needs Playwright's system libraries on Forge. The first run failed with
`libatomic.so.1: cannot open shared object file`. Install it once with
`sudo dnf install -y libatomic`; if the browser step then names another missing library, install
that the same way. Until then the nightly run reports the browser step as failed and everything
else as normal.

## Install (once)

Run these one at a time from a checkout of the repository on Forge.

- `mkdir -p ~/.local/share/gtq-ci ~/.config/systemd/user`
- `cp tools/forge_ci.py ~/.local/share/gtq-ci/`
- `cp deploy/forge/gtq-ci.service deploy/forge/gtq-ci.timer deploy/forge/gtq-ci-weekly.service deploy/forge/gtq-ci-weekly.timer ~/.config/systemd/user/`
- `cp -n deploy/forge/gtq-ci.env.example ~/.config/gtq-ci.env`
- `systemctl --user daemon-reload`
- `systemctl --user enable --now gtq-ci.timer gtq-ci-weekly.timer`

## What it does

- Nightly at about 03:30: Python 3.13, the static checks, the tests in eight shards side by side, the browser
  tests and the clean-export check.
- Sundays at about 04:30: the tests on Python 3.10 and 3.12 as well, so the declared floor stays tested.
- A log per step is kept under `~/.local/state/gtq-ci/<date>/` for 14 days, with `result.json`.
- An ntfy message goes out only on a failure, if `NTFY_URL` is set in `~/.config/gtq-ci.env`.

## Use

- Run it now: `systemctl --user start gtq-ci.service`, then `journalctl --user -u gtq-ci -f`.
- Run another branch: `python3 ~/.local/share/gtq-ci/forge_ci.py --ref <branch>`.
- See the next run: `systemctl --user list-timers 'gtq-ci*'`.
- Turn it off: `systemctl --user disable --now gtq-ci.timer gtq-ci-weekly.timer`.

Nothing runs on a pull request. Run `make check` before opening one.
