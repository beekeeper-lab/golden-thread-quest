"""The pilot pre-check, run from the Forge reviewer's timer instead of a GitHub Action (ADR-050).

This does what `.github/workflows/pilot-precheck.yml` did. For every open `pilot/*` pull request
whose current commit has not been checked yet it:

  1. fetches the participant's files as data (`tools/fetch_pr_data.sh`): never executed;
  2. runs `tools/precheck.py` from the merged base checkout, which only parses them;
  3. sets the `gtq:` label (`ready-for-review`, `needs-fixes` or `reviewed`) and clears the stale
     ones, which is what the review sweep looks for;
  4. keeps one sticky status comment, and announces each review decision once in a new comment
     (a new comment is what makes GitHub email the participant);
  5. tells the owner, over ntfy, when a hand-in first becomes ready.

It posts as the machine's own GitHub login. Comments are found by their hidden marker, whatever
account wrote them, so the older ones the `github-actions` bot wrote are replaced once, not
duplicated. Stdlib only. Each step is a function that takes `gh` so a test can fake GitHub.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

MARKER = "<!-- gtq-precheck -->"
REVIEW_MARKER = "<!-- gtq-review-ready:{review_id} -->"
LABELS = ("gtq:needs-fixes", "gtq:ready-for-review", "gtq:reviewed")
# Everything a new push starts over: the pre-check's own labels and the reviewer's.
RESET = (*LABELS, "gtq:needs-human", "gtq:ai-approve", "gtq:ai-changes")
READY = "gtq:ready-for-review"

Gh = Callable[..., str]


def gh(*args: str, stdin: str | None = None) -> str:
    done = subprocess.run(  # noqa: S603
        ["gh", *args],  # noqa: S607
        input=stdin,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if done.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])}: {done.stderr.strip()[:200]}")
    return done.stdout


def label_changes(had: set[str], label: str | None) -> tuple[list[str], list[str], bool]:
    """(labels to remove, labels to add, whether the hand-in has newly become ready)."""
    remove = [name for name in RESET if name in had and name != label]
    add = [label] if label and label not in had else []
    return remove, add, label == READY and READY not in had


def set_labels(repo: str, number: int, label: str | None, run: Gh = gh) -> bool:
    """Apply the verdict's label. True if the hand-in is newly ready for review."""
    had = {
        name
        for name in run(
            "pr", "view", str(number), "--repo", repo, "--json", "labels", "--jq",
            "[.labels[].name] | join(\",\")",
        ).strip().split(",")
        if name
    }  # fmt: skip
    remove, add, newly = label_changes(had, label)
    for name in LABELS:
        run("label", "create", name, "--repo", repo, "--force")
    for name in remove:
        run("pr", "edit", str(number), "--repo", repo, "--remove-label", name)
    for name in add:
        run("pr", "edit", str(number), "--repo", repo, "--add-label", name)
    return newly


def _comments(repo: str, number: int, marker: str, run: Gh) -> list[dict[str, Any]]:
    """The comments that carry this hidden marker, from any author."""
    out = run("api", "--paginate", "--slurp", f"repos/{repo}/issues/{number}/comments?per_page=100")
    pages = json.loads(out or "[]")
    flat = [c for page in pages for c in (page if isinstance(page, list) else [page])]
    return [c for c in flat if marker in (c.get("body") or "")]


def sticky_comment(repo: str, number: int, body: Path, me: str, run: Gh = gh) -> None:
    """One status comment per pull request, edited in place. An edit sends no email."""
    found = _comments(repo, number, MARKER, run)
    mine = next((c for c in found if (c.get("user") or {}).get("login") == me), None)
    for other in found:  # an older comment by another account cannot be edited: replace it
        if other is not mine:
            run("api", "--method", "DELETE", f"repos/{repo}/issues/comments/{other['id']}")
    if mine:
        run(
            "api", "--method", "PATCH", f"repos/{repo}/issues/comments/{mine['id']}",
            "-F", f"body=@{body}",
        )  # fmt: skip
    else:
        run("pr", "comment", str(number), "--repo", repo, "--body-file", str(body))


def announce(repo: str, number: int, reviews: Path, run: Gh = gh) -> list[str]:
    """Post each review decision once, as a new comment. Returns the ids announced."""
    announced: list[str] = []
    if not reviews.is_dir():
        return announced
    for file in sorted(reviews.glob("*.md")):
        review_id = file.stem
        if not review_id or any(not (c.isalnum() or c in "_-") for c in review_id):
            continue
        if _comments(repo, number, REVIEW_MARKER.format(review_id=review_id), run):
            continue
        run("pr", "comment", str(number), "--repo", repo, "--body-file", str(file))
        announced.append(review_id)
    return announced


def trusts_reviews(repo: str, number: int, author: str, run: Gh = gh) -> bool:
    """True when someone other than the author has a commit on the branch (the reviewer's).

    Commit authorship is not signed, so this keeps a casual forgery from being announced; it is
    not proof. Only a reviewer's decision, read by a person, is ever "verified".
    """
    out = run("api", "--paginate", f"repos/{repo}/pulls/{number}/commits", "--jq",
              ".[] | select(.author.login != null) | .author.login")  # fmt: skip
    return any(login and login != author for login in out.split())


def _python(base: Path, script: str, *args: str) -> list[str]:
    return ["uv", "run", "--quiet", "--project", str(base), "python", str(base / script), *args]


def check_one(
    pr: dict[str, Any],
    repo: str,
    base: Path,
    work: Path,
    me: str,
    env: dict[str, str],
    notify: Callable[[str], None],
    run: Gh = gh,
) -> None:
    """Fetch, check, label and comment on one pull request. Raises if a step fails."""
    number = int(pr["number"])
    out = work / f"precheck-{number}"
    out.mkdir(parents=True, exist_ok=True)
    trust = ["--trust-reviews"] if trusts_reviews(repo, number, pr["author"]["login"], run) else []
    for cmd in (
        ["tools/fetch_pr_data.sh", str(number), str(out)],
        _python(
            base, "tools/precheck.py",
            *trust,
            "--participant-root", str(out / "participant"),
            "--files-json", str(out / "files.json"),
            "--json", str(out / "verdict.json"),
            "--comment", str(out / "comment.md"),
            "--review-dir", str(out / "reviews"),
        ),
    ):  # fmt: skip
        done = subprocess.run(  # noqa: S603
            cmd, cwd=base, env=env, capture_output=True, text=True, timeout=600, check=False
        )
        if done.returncode != 0:
            raise RuntimeError(
                f"{Path(cmd[0]).name}: {(done.stderr or done.stdout).strip()[-300:]}"
            )
    verdict = json.loads((out / "verdict.json").read_text(encoding="utf-8"))
    newly = set_labels(repo, number, verdict.get("label") or None, run)
    sticky_comment(repo, number, out / "comment.md", me, run)
    announce(repo, number, out / "reviews", run)
    if newly:
        notify(f"PR #{number} passed the automatic check: https://github.com/{repo}/pull/{number}")


def sweep(
    repo: str,
    base: Path,
    work: Path,
    state: Path,
    env: dict[str, str],
    notify: Callable[[str], None],
    run: Gh = gh,
) -> list[int]:
    """Pre-check every open pilot pull request whose newest commit has not been checked.

    Returns the numbers that failed, so the caller can retry them on the next run.
    """
    prs = json.loads(
        run(
            "pr",
            "list",
            "--repo",
            repo,
            "--state",
            "open",
            "--limit",
            "100",
            "--json",
            "number,headRefName,headRefOid,author",
        )
    )
    pilots = [p for p in prs if str(p["headRefName"]).startswith("pilot/")]
    path = state / "precheck.json"
    try:
        seen: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    todo = [p for p in pilots if seen.get(str(p["number"])) != p["headRefOid"]]
    if not todo:
        return []
    me = run("api", "user", "--jq", ".login").strip()
    failed: list[int] = []
    for pr in todo:
        number = int(pr["number"])
        print(f"  pre-check #{number} at {str(pr['headRefOid'])[:7]}")
        try:
            check_one(pr, repo, base, work, me, env, notify, run)
        except Exception as exc:  # one bad pull request must not stop the others
            print(f"    {type(exc).__name__}: {exc}")
            failed.append(number)
            continue
        seen[str(number)] = str(pr["headRefOid"])
        path.write_text(json.dumps(seen, indent=2), encoding="utf-8")
    return failed
