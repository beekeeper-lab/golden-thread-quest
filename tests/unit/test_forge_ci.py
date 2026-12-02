"""The Forge CI runner builds the plan and reports failures (ADR-049)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import forge_ci


def _names(steps: list[forge_ci.Step]) -> list[str]:
    return [s.name for s in steps]


def test_nightly_runs_every_check_once_on_the_newest_python() -> None:
    names = _names(forge_ci.plan(forge_ci.NIGHTLY))
    for check in ("format-check", "lint", "typecheck", "yaml-safe", "secret-scan"):
        assert f"{check} 3.13" in names
    assert "browser 3.13" in names
    assert "clean export" in names


def test_every_version_runs_every_shard_and_each_has_its_own_scratch_name() -> None:
    steps = forge_ci.plan(forge_ci.WEEKLY)
    shards = [s for s in steps if s.name.startswith("tests ")]
    assert len(shards) == 3 * forge_ci.SHARDS
    assert len({s.env["GTQ_CI_SHARD"] for s in shards}) == len(shards)
    indexes = {s.cmd[-1] for s in shards if " 3.10 " in s.name}
    assert indexes == {f"SHARD_INDEX={i}" for i in range(forge_ci.SHARDS)}


def test_the_floor_versions_run_tests_only() -> None:
    names = _names(forge_ci.plan(forge_ci.WEEKLY))
    assert not any(n.startswith(("lint 3.10", "browser 3.10", "browser 3.12")) for n in names)


def test_installs_come_before_the_checks_and_the_tests() -> None:
    steps = forge_ci.plan(forge_ci.WEEKLY)
    install = max(s.group for s in steps if s.name.startswith("install"))
    assert all(s.group > install for s in steps if not s.name.startswith("install"))


def test_shards_share_a_group_so_they_run_side_by_side() -> None:
    steps = forge_ci.plan(forge_ci.NIGHTLY)
    groups = {s.group for s in steps if s.name.startswith("tests ")}
    assert len(groups) == 1


def test_a_pull_request_is_never_run() -> None:
    source = Path(forge_ci.__file__).read_text(encoding="utf-8")
    assert "pull/" not in source and "refs/pull" not in source


def test_summary_names_what_failed() -> None:
    ok = forge_ci.Outcome("lint 3.13", True, 1.0, "a.log")
    bad = forge_ci.Outcome("tests 3.13 shard 2/8", False, 1.0, "b.log")
    assert forge_ci.summary([ok]) == "CI passed: 1 steps"
    assert forge_ci.summary([ok, bad]) == "CI failed: tests 3.13 shard 2/8"


def test_summary_caps_a_long_list_of_failures() -> None:
    bad = [forge_ci.Outcome(f"s{i}", False, 1.0, "x.log") for i in range(9)]
    assert forge_ci.summary(bad).endswith("and 3 more")


def test_run_group_keeps_a_log_and_reports_the_exit_status(tmp_path: Path) -> None:
    clone, logs, scratch = tmp_path / "c", tmp_path / "l", tmp_path / "s"
    for folder in (clone, logs, scratch):
        folder.mkdir()
    steps = [
        forge_ci.Step("good one", ("sh", "-c", "echo hello"), 0),
        forge_ci.Step("bad one", ("sh", "-c", "echo oops; exit 3"), 0),
    ]
    good, bad = forge_ci.run_group(steps, clone, logs, scratch)
    assert good.ok and not bad.ok
    assert "hello" in Path(good.log).read_text(encoding="utf-8")
    assert "oops" in Path(bad.log).read_text(encoding="utf-8")
