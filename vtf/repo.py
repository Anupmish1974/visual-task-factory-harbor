"""Deterministic checkout of the pinned baseline commit."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def checkout(url: str, commit: str, workdir: Path, repo_path: Path | None = None) -> Path:
    """Return a repo directory whose HEAD is exactly `commit`.

    Fails loudly (never silently falls back to another revision) when the SHA is
    malformed, missing from the repository, or the checkout lands elsewhere.
    """
    if not SHA_RE.match(commit):
        raise ValueError(f"commit must be a full 40-char lowercase SHA, got {commit!r}")

    if repo_path is not None:
        repo = Path(repo_path)
    else:
        repo = Path(workdir)
        if not (repo / ".git").exists():
            repo.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", url], check=True)
        have = subprocess.run(
            ["git", "-C", str(repo), "cat-file", "-e", f"{commit}^{{commit}}"], capture_output=True
        )
        if have.returncode != 0:
            subprocess.run(["git", "-C", str(repo), "fetch", "-q", "--depth", "1", "origin", commit], check=True)

    exists = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "-e", f"{commit}^{{commit}}"], capture_output=True
    )
    if exists.returncode != 0:
        raise RuntimeError(f"commit {commit} does not exist in {repo} - check config.toml")
    _git(repo, "checkout", "-q", "--detach", commit)
    head = _git(repo, "rev-parse", "HEAD")
    if head != commit:
        raise RuntimeError(f"HEAD is {head}, expected {commit}")
    return repo


def describe(repo: Path, commit: str) -> str:
    """Nearest tag description, for human-readable provenance."""
    try:
        return _git(repo, "describe", "--tags", "--always", commit)
    except subprocess.CalledProcessError:
        return commit[:7]
