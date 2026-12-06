"""The pilot pre-check that runs on the Forge timer instead of a GitHub Action (ADR-050)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import forge_precheck as fp  # noqa: E402


class FakeGh:
    """Records every call and answers the few GitHub reads the pre-check makes."""

    def __init__(self, *, labels: str = "", comments: list[dict[str, Any]] | None = None) -> None:
        self.labels = labels
        self.comments = comments or []
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, *args: str, **_: Any) -> str:
        self.calls.append(args)
        if args[:2] == ("pr", "view"):
            return self.labels
        if args[0] == "api" and "--slurp" in args:
            return json.dumps([self.comments])
        return ""

    def verbs(self, *prefix: str) -> list[tuple[str, ...]]:
        return [c for c in self.calls if c[: len(prefix)] == prefix]


def test_a_new_push_clears_stale_labels_and_adds_the_verdict() -> None:
    had = {"gtq:reviewed", "gtq:ai-approve", "gtq:needs-human"}
    remove, add, newly = fp.label_changes(had, "gtq:ready-for-review")
    assert set(remove) == had
    assert add == ["gtq:ready-for-review"]
    assert newly


def test_a_hand_in_already_ready_is_not_announced_again() -> None:
    assert fp.label_changes({"gtq:ready-for-review"}, "gtq:ready-for-review") == ([], [], False)


def test_no_label_removes_every_pre_check_label() -> None:
    remove, add, newly = fp.label_changes({"gtq:needs-fixes"}, None)
    assert remove == ["gtq:needs-fixes"]
    assert add == []
    assert not newly


def test_set_labels_edits_the_pull_request_and_reports_newly_ready() -> None:
    gh = FakeGh(labels="gtq:reviewed")
    assert fp.set_labels("o/r", 7, "gtq:ready-for-review", gh) is True
    assert ("pr", "edit", "7", "--repo", "o/r", "--remove-label", "gtq:reviewed") in gh.calls
    assert ("pr", "edit", "7", "--repo", "o/r", "--add-label", "gtq:ready-for-review") in gh.calls


def test_the_sticky_comment_is_created_when_none_exists(tmp_path: Path) -> None:
    gh = FakeGh()
    body = tmp_path / "comment.md"
    body.write_text(fp.MARKER)
    fp.sticky_comment("o/r", 7, body, "me", gh)
    assert gh.verbs("pr", "comment")
    assert not gh.verbs("api", "--method")


def test_the_sticky_comment_is_edited_in_place_when_it_is_ours(tmp_path: Path) -> None:
    gh = FakeGh(comments=[{"id": 11, "user": {"login": "me"}, "body": fp.MARKER}])
    body = tmp_path / "comment.md"
    body.write_text(fp.MARKER)
    fp.sticky_comment("o/r", 7, body, "me", gh)
    assert gh.verbs("api", "--method", "PATCH", "repos/o/r/issues/comments/11")
    assert not gh.verbs("pr", "comment")


def test_the_old_bot_comment_is_replaced_once_not_duplicated(tmp_path: Path) -> None:
    old = {"id": 5, "user": {"login": "github-actions[bot]"}, "body": fp.MARKER}
    gh = FakeGh(comments=[old])
    body = tmp_path / "comment.md"
    body.write_text(fp.MARKER)
    fp.sticky_comment("o/r", 7, body, "me", gh)
    assert gh.verbs("api", "--method", "DELETE", "repos/o/r/issues/comments/5")
    assert gh.verbs("pr", "comment")


def test_each_review_decision_is_announced_once_whoever_wrote_the_earlier_one(
    tmp_path: Path,
) -> None:
    reviews = tmp_path / "reviews"
    reviews.mkdir()
    (reviews / "review-1.md").write_text("one")
    (reviews / "review-2.md").write_text("two")
    (reviews / "bad id;rm.md").write_text("no")
    seen = {
        "id": 9,
        "user": {"login": "github-actions[bot]"},
        "body": "<!-- gtq-review-ready:review-1 -->",
    }
    gh = FakeGh(comments=[seen])
    assert fp.announce("o/r", 7, reviews, gh) == ["review-2"]


def _pr(number: int, branch: str, sha: str) -> dict[str, Any]:
    return {"number": number, "headRefName": branch, "headRefOid": sha, "author": {"login": "p"}}


def _sweep(
    tmp_path: Path, prs: list[dict[str, Any]], checked: list[int], fail: set[int] = frozenset()
) -> list[int]:  # type: ignore[assignment]
    def gh(*args: str, **_: Any) -> str:
        return json.dumps(prs) if args[:2] == ("pr", "list") else "me\n"

    def check(pr: dict[str, Any], *_: Any, **__: Any) -> None:
        if pr["number"] in fail:
            raise RuntimeError("boom")
        checked.append(pr["number"])

    original = fp.check_one
    fp.check_one = check  # type: ignore[assignment]
    try:
        return fp.sweep("o/r", tmp_path, tmp_path, tmp_path, {}, lambda _: None, gh)
    finally:
        fp.check_one = original  # type: ignore[assignment]


def test_only_pilot_branches_with_an_unchecked_commit_are_checked(tmp_path: Path) -> None:
    prs = [_pr(1, "pilot/a", "aaa"), _pr(2, "feature/x", "bbb")]
    checked: list[int] = []
    assert _sweep(tmp_path, prs, checked) == []
    assert checked == [1]
    checked.clear()
    assert _sweep(tmp_path, prs, checked) == []  # same commit: nothing to do
    assert checked == []
    prs[0]["headRefOid"] = "ccc"  # a new push, or the reviewer's own commit
    assert _sweep(tmp_path, prs, checked) == []
    assert checked == [1]


def test_a_failed_check_is_retried_on_the_next_run(tmp_path: Path) -> None:
    prs = [_pr(1, "pilot/a", "aaa"), _pr(3, "pilot/c", "ccc")]
    checked: list[int] = []
    assert _sweep(tmp_path, prs, checked, fail={1}) == [1]
    assert checked == [3]  # one failing hand-in does not stop the other
    checked.clear()
    assert _sweep(tmp_path, prs, checked) == []
    assert checked == [1]


def test_the_pre_check_never_checks_out_installs_or_runs_participant_files() -> None:
    text = (ROOT / "tools" / "forge_precheck.py").read_text(encoding="utf-8")
    source = text[text.index('MARKER = "') :]  # the code, not the module docstring
    for forbidden in ("checkout", "pytest", "pip install", "shell=True", "exec("):
        assert forbidden not in source, forbidden
    assert "tools/fetch_pr_data.sh" in source  # the data-only fetch
    assert "tools/precheck.py" in source  # which only parses
