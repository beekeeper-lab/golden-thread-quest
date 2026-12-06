"""Run the full test suite on a machine of the owner's, from a timer (ADR-049).

This does what .github/workflows/ci.yml did, with the machine's own CPUs instead of GitHub
Actions minutes. Stdlib only. Each run:

  1. clones the program repository's main branch fresh, so what runs is merged code and never a
     working checkout, and never a pull request (a pull request can come from a fork, and this
     machine would execute its tests);
  2. makes one virtual environment per Python version and runs the same Makefile targets CI ran:
     the static checks, the tests split into shards that run side by side, the browser suite
     and the clean-export check;
  3. keeps a log per step, and sends an ntfy message only when something fails.

The nightly run covers the newest Python. `--weekly` adds the declared floor (3.10) and 3.12 for
the tests alone, so `requires-python` stays a claim something tests.

Settings come from the environment (the unit's EnvironmentFile): the optional NTFY_URL.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

REPO = "beekeeper-lab/golden-thread-quest"
SHARDS = 8
NIGHTLY = ("3.13",)
WEEKLY = ("3.10", "3.12", "3.13")
KEEP_DAYS = 14
PLAIN = ("PATH", "HOME", "LANG", "USER", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME")
# Lets `git clone` use the machine's GitHub login, so a private fork of the program still works.
GIT_AUTH = {
    "GIT_CONFIG_COUNT": "1",
    "GIT_CONFIG_KEY_0": "credential.helper",  # secret-scan: allow
    "GIT_CONFIG_VALUE_0": "!gh auth git-credential",
}


@dataclass(frozen=True)
class Step:
    """One command. Steps in the same `group` run side by side; groups run in order."""

    name: str
    cmd: tuple[str, ...]
    group: int
    timeout: int = 3600
    env: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Outcome:
    name: str
    ok: bool
    seconds: float
    log: str


def plan(
    versions: tuple[str, ...], *, shards: int = SHARDS, first: str | None = None
) -> list[Step]:
    """The steps for these Python versions, in the order they must run.

    The static checks, the browser suite and the clean-export check run once, on the newest
    version. Every version runs the tests, split into `shards` parts.
    """
    newest = first or max(versions, key=lambda v: tuple(int(p) for p in v.split(".")))
    steps: list[Step] = []
    group = 0
    for version in versions:
        extra = ".[dev,ui]" if version == newest else ".[dev]"
        venv = f".venv-{version}"
        steps.append(
            Step(
                f"install {version}",
                (
                    "sh",
                    "-c",
                    f"uv venv {venv} --python {version} && "
                    f'uv pip install --python {venv}/bin/python -e "{extra}"',
                ),
                group,
                timeout=1800,
            )
        )
    group += 1
    for target in ("format-check", "lint", "typecheck", "yaml-safe", "secret-scan"):
        steps.append(Step(f"{target} {newest}", ("make", f"VENV=.venv-{newest}", target), group))
    group += 1
    for version in versions:
        for index in range(shards):
            steps.append(
                Step(
                    f"tests {version} shard {index + 1}/{shards}",
                    (
                        "make",
                        f"VENV=.venv-{version}",
                        "test-shard",
                        f"SHARD_COUNT={shards}",
                        f"SHARD_INDEX={index}",
                    ),
                    group,
                    timeout=3 * 3600,
                    env={"GTQ_CI_SHARD": f"{version}-{index}"},
                )
            )
    group += 1
    steps.append(
        Step(
            f"browser {newest}",
            (
                "sh",
                "-c",
                f".venv-{newest}/bin/playwright install chromium && "
                f"make VENV=.venv-{newest} test-ui",
            ),
            group,
            timeout=3600,
        )
    )
    steps.append(Step("clean export", ("make", "verify-package"), group, timeout=1800))
    return steps


def _env(add: dict[str, str] | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k in PLAIN}
    return {**env, **(add or {})}


def _kill(proc: subprocess.Popen[bytes]) -> None:
    with contextlib.suppress(ProcessLookupError):
        os.killpg(proc.pid, signal.SIGKILL)
    proc.wait()


def run_group(steps: list[Step], clone: Path, logs: Path, scratch: Path) -> list[Outcome]:
    """Start every step in the group at once, wait for all, and keep each one's log."""
    running: list[tuple[Step, subprocess.Popen[bytes], Path, float]] = []
    for step in steps:
        log = logs / (step.name.replace(" ", "-").replace("/", "of") + ".log")
        # A private temporary folder per step, so shards that share a name never collide.
        tmp = scratch / log.stem
        tmp.mkdir(parents=True, exist_ok=True)
        handle = log.open("wb")
        proc = subprocess.Popen(  # noqa: S603
            step.cmd, cwd=clone, env=_env({**step.env, "TMPDIR": str(tmp)}),
            stdout=handle, stderr=subprocess.STDOUT, start_new_session=True,
        )  # fmt: skip
        running.append((step, proc, log, time.monotonic()))
    outcomes: list[Outcome] = []
    for step, proc, log, started in running:
        remaining = max(1.0, step.timeout - (time.monotonic() - started))
        try:
            code = proc.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            _kill(proc)
            code = -1
        outcomes.append(Outcome(step.name, code == 0, time.monotonic() - started, str(log)))
    return outcomes


def summary(outcomes: list[Outcome]) -> str:
    failed = [o for o in outcomes if not o.ok]
    if not failed:
        return f"CI passed: {len(outcomes)} steps"
    names = ", ".join(o.name for o in failed[:6])
    more = f" and {len(failed) - 6} more" if len(failed) > 6 else ""
    return f"CI failed: {names}{more}"


def _notify(message: str) -> None:
    url = os.environ.get("NTFY_URL")
    if url:
        subprocess.run(  # noqa: S603
            ["curl", "-fsS", "-H", "Title: Golden Thread Quest CI", "-d", message, url],  # noqa: S607
            env=_env(), timeout=30, check=False,
        )  # fmt: skip


def _prune(state: Path) -> None:
    cutoff = time.time() - KEEP_DAYS * 86400
    for old in state.glob("20*"):
        if old.is_dir() and old.stat().st_mtime < cutoff:
            shutil.rmtree(old, ignore_errors=True)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--ref", default="main", help="branch to run (default: main)")
    parser.add_argument("--weekly", action="store_true", help="also run Python 3.10 and 3.12")
    args = parser.parse_args(argv[1:])

    state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "gtq-ci"
    state.mkdir(parents=True, exist_ok=True)
    lock = (state / "lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("another CI run is still going; skipping this one")
        return 0

    stamp = time.strftime("%Y-%m-%d-%H%M")
    logs = state / stamp
    logs.mkdir()
    steps = plan(WEEKLY if args.weekly else NIGHTLY)
    outcomes: list[Outcome] = []
    # On disk, not in /tmp: /tmp is RAM-backed on Fedora, and a weekly run (three Pythons, 24
    # shards, a clean-export check) filled it ("No space left on device", 2026-12-06).
    work_root = state / "work"
    work_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="run-", dir=work_root) as work:
        clone = Path(work) / "program"
        scratch = Path(work) / "tmp"
        scratch.mkdir()
        url = f"https://github.com/{args.repo}"
        cloned = subprocess.run(  # noqa: S603
            ["git", "clone", "--quiet", "--branch", args.ref, url, str(clone)],  # noqa: S607
            env=_env(GIT_AUTH), capture_output=True, text=True, timeout=600, check=False,
        )  # fmt: skip
        if cloned.returncode != 0:
            message = f"CI could not clone {args.ref}: {cloned.stderr.strip()[-200:]}"
            print(message)
            _notify(message)
            return 1
        for group in sorted({s.group for s in steps}):
            outcomes += run_group([s for s in steps if s.group == group], clone, logs, scratch)
            if any(not o.ok for o in outcomes if o.name.startswith("install")):
                break  # nothing after a failed install can mean anything
    (logs / "result.json").write_text(
        json.dumps([o.__dict__ for o in outcomes], indent=2), encoding="utf-8"
    )
    message = summary(outcomes)
    print(f"{message}; logs in {logs}")
    if any(not o.ok for o in outcomes):
        _notify(f"{message}. Logs: {logs}")
    _prune(state)
    return 0 if all(o.ok for o in outcomes) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
