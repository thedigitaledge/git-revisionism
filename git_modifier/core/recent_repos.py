import os
import json
from typing import List

RECENT_FILE = os.path.expanduser("~/.git_modifier_recent.json")


def get_recent_repos() -> List[str]:
    if not os.path.exists(RECENT_FILE):
        return []
    try:
        with open(RECENT_FILE, "r") as f:
            data = json.load(f)
            if isinstance(data, list):
                # Filter to paths that exist
                return [p for p in data if isinstance(p, str) and os.path.isdir(p)]
    except Exception:
        pass
    return []


def add_recent_repo(repo_path: str) -> None:
    abs_path = os.path.abspath(repo_path)
    if not os.path.isdir(abs_path):
        return

    recent = get_recent_repos()
    if abs_path in recent:
        recent.remove(abs_path)
    recent.insert(0, abs_path)
    recent = recent[:20]  # keep top 20

    try:
        with open(RECENT_FILE, "w") as f:
            json.dump(recent, f, indent=2)
    except Exception:
        pass


def remove_recent_repo(repo_path: str) -> None:
    abs_path = os.path.abspath(repo_path)
    recent = get_recent_repos()
    if abs_path in recent:
        recent.remove(abs_path)
        try:
            with open(RECENT_FILE, "w") as f:
                json.dump(recent, f, indent=2)
        except Exception:
            pass
