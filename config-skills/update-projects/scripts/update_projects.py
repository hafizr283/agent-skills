#!/usr/bin/env python3
"""Refresh GitHub metadata and source-tree evidence in projects.json without overwriting claims."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "antigravity-update-projects"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def refresh_project(project: dict, checked_at: str) -> tuple[dict, str | None]:
    repository = project.get("repository")
    if not repository:
        return project, "missing repository"
    try:
        metadata = get_json(f"https://api.github.com/repos/{repository}")
        branch = metadata.get("default_branch") or "main"
        tree = get_json(f"https://api.github.com/repos/{repository}/git/trees/{branch}?recursive=1")
        paths = sorted(item["path"] for item in tree.get("tree", []) if item.get("type") == "blob")
        snapshot = project.setdefault("repository_snapshot", {})
        snapshot.update({
            "default_branch": branch,
            "language": metadata.get("language"),
            "description": metadata.get("description"),
            "pushed_at": metadata.get("pushed_at"),
            "archived": metadata.get("archived"),
            "stars": metadata.get("stargazers_count"),
            "source_tree_checked_at": checked_at,
            "source_tree_file_count": len(paths),
            "source_tree_sha": tree.get("sha"),
        })
        project["last_metadata_refresh"] = checked_at
        return project, None
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, KeyError, json.JSONDecodeError) as exc:
        return project, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", default=r"E:\coach\projects.json")
    args = parser.parse_args()
    with open(args.registry, "r", encoding="utf-8") as handle:
        registry = json.load(handle)
    checked_at = now()
    failures = []
    for project in registry.get("projects", []):
        _, error = refresh_project(project, checked_at)
        if error:
            failures.append({"repository": project.get("repository"), "error": error})
    registry["verification_policy"]["last_registry_audit"] = checked_at[:10]
    registry["last_metadata_refresh"] = checked_at
    registry["metadata_refresh_failures"] = failures
    temporary = f"{args.registry}.tmp"
    with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(registry, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace(temporary, args.registry)
    print(json.dumps({"registry": args.registry, "checked_at": checked_at, "projects": len(registry.get("projects", [])), "failures": failures}, indent=2))
    return 0 if not failures else 2


if __name__ == "__main__":
    sys.exit(main())
