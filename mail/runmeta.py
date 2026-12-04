"""What a run actually ran: the app's commit, this repository's commit, and the engine as it reports itself.

A result that only names the model cannot be compared with a later one: the questions get edited, the app moves on,
and the engine installed is not always the one the recipe names. The runners put collect() into each result under
"run"; compare.py reads it and says when two results are not like for like. Stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import urllib.request


def _git(path: str, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def checkout(path: str) -> dict:
    """Commit of a checkout and whether it has uncommitted changes (empty when it is not a git checkout)."""
    commit = _git(path, "rev-parse", "HEAD")
    if not commit:
        return {}
    # untracked files do not count: results are written into this repository, so every run after the first would be dirty
    return {"commit": commit[:12], "dirty": bool(_git(path, "status", "--porcelain", "--untracked-files=no"))}


def _plain(o):
    """Sets have no order of their own (and their printed order changes from one run to the next): sort them."""
    if isinstance(o, (set, frozenset)):
        return sorted(o, key=str)
    return str(o)


def items_sha256(items) -> str:
    """One hash over the questions as run. Editing a question changes it; running again does not."""
    return hashlib.sha256(json.dumps(items, ensure_ascii=False, sort_keys=True, default=_plain).encode("utf-8")).hexdigest()


def engine(base_url: str | None, api_key: str | None) -> dict:
    """Ask the engine what it is: the Server header, the models it lists, and /v1/status where there is one
    (luoke-engine reports its version and loaded models there). Nothing is assumed from the recipe."""
    if not base_url or not base_url.startswith("http"):
        return {}
    headers = {"Authorization": "Bearer " + api_key} if api_key else {}
    out: dict = {}

    def get(path: str):
        req = urllib.request.Request(base_url.rstrip("/") + path, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.headers.get("Server"), json.loads(r.read().decode("utf-8"))

    try:
        server, models = get("/models")
        out["server"] = server
        out["models"] = sorted(m.get("id") for m in models.get("data", []) if isinstance(m, dict))
    except Exception as e:  # noqa: BLE001 -- an engine that cannot be asked is recorded as such
        out["error"] = str(e)[:120]
        return out
    try:
        _, status = get("/status")
        out["status"] = {k: status[k] for k in ("version", "models") if k in status}
    except Exception:  # noqa: BLE001 -- most engines have no such endpoint
        pass
    return out


def collect(*, app_root: str, bench_root: str, base_url: str | None, api_key: str | None, notes: list[str] | None = None) -> dict:
    """Goes into a result under "run"."""
    run = {"app": dict(checkout(app_root), path=os.path.basename(app_root.rstrip("/"))), "bench": checkout(bench_root),
           "engine": engine(base_url, api_key)}
    for what, key in (("the app", "app"), ("this repository", "bench")):
        if not run[key].get("commit"):
            print(f"note: {what} is not a git checkout here, so the result records no commit for it (pass it with --note)", file=sys.stderr)
    if run["engine"] and not (run["engine"].get("status") or {}).get("version"):
        print("note: the engine does not report a version, so the result records none (pass it with --note)", file=sys.stderr)
    if notes:
        bad = [n for n in notes if "=" not in n]
        if bad:
            raise SystemExit(f"--note wants key=value, got {bad[0]!r}")
        run["notes"] = dict(n.split("=", 1) for n in notes)
    return run
