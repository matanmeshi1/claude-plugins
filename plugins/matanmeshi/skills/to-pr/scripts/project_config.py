#!/usr/bin/env python3
"""Per-user, per-project settings of to-pr, kept outside every repository.

  project_config.py get <setting>            prints the value, or `unset`
  project_config.py set <setting> <value>    true/false are stored as booleans

The project is the current repository, keyed by its `origin` remote (so every clone and worktree of it shares
the settings), else by its top-level path. Settings live in ~/.claude/matanmeshi/to-pr/projects.json
(TO_PR_CONFIG overrides the path).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

DEFAULT_PATH = Path.home() / ".claude" / "matanmeshi" / "to-pr" / "projects.json"


def config_path() -> Path:
    return Path(os.environ.get("TO_PR_CONFIG", DEFAULT_PATH))


def _git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else ""


def normalize_remote(url: str) -> str:
    """`git@github.com:Owner/Repo.git` and `https://github.com/Owner/Repo` are the same project."""
    url = re.sub(r"^[a-z+]+://", "", url.strip())
    url = re.sub(r"^[^@/]+@", "", url)  # user (and any credentials) before the host
    url = url.replace(":", "/", 1) if re.match(r"^[^/]+:(?!\d+/)", url) else url
    url = re.sub(r"\.git$", "", url.rstrip("/"))
    host, _, path = url.partition("/")
    return f"{host.lower()}/{path}"


def project_key() -> str:
    remote = _git("remote", "get-url", "origin")
    if remote:
        return normalize_remote(remote)
    common = _git("rev-parse", "--path-format=absolute", "--git-common-dir")
    if not common:
        sys.exit("project_config.py: not inside a git repository")
    return str(Path(common).parent)  # the main checkout, shared by its worktrees


def parse_value(raw: str):
    return {"true": True, "false": False}.get(raw.lower(), raw)


def load(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("get", "set") or (argv[0] == "set") != (len(argv) == 3):
        print(__doc__, file=sys.stderr)
        return 2
    path, key, setting = config_path(), project_key(), argv[1]
    data = load(path)
    if argv[0] == "get":
        value = data.get(key, {}).get(setting)
        print("unset" if value is None else json.dumps(value))
        return 0
    entry = data.setdefault(key, {})
    entry[setting] = parse_value(argv[2])
    entry["updated"] = date.today().isoformat()
    save(path, data)
    print(f"{key}: {setting} = {json.dumps(entry[setting])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
